# SUPERFORGE GT — the baked-lines rollout: remediation-1

Remediation of `docs/audit/forge_gt-lines-audit-1.md` (audit-1 of the
baked-lines rollout, `d681a89f`). In scope: A1-0, A1-1, A1-2, A1-3, A1-4,
A1-9, A1-10, A1-11, A1-12, A1-13. Out of scope and unchanged in behaviour
(left recorded): A1-5, A1-6, A1-7, A1-8, A1-14, A1-15.

Every number below was measured on the emulator (Mesen2 lockstep core) from
a frozen copy of the build named with it, each process with its own
`SF_MESEN_HOME`. "Before" is audit-1's frozen `f0` (ROM
`6317cea493421956f97f1be45544ea6e`, the rollout's final build); "after" is
the remediated build, ROM **`20afac4b9004a94392d6bafc290681d6`** (frozen
as `a30`). Scratch: `<scratch>/lines_rem1/` (`logs/`, the scripts named).
The machine was shared with two other agents' emulator farms (load 20–65 on
8 cores): wall times are long for that reason.

**Outcome.** A1-0, A1-1, A1-2, A1-3, A1-9, A1-10, A1-11, A1-12, A1-13:
done. A1-4: measured (no rival was held behind a slower one in any of 48
whole races; passes stay rare because the fields' pace gaps are 1.5–3 %),
and a pass now begins only where it can be finished (`fgtl_reach`). One
part of the brief NOT met: of audit-1's two green plants, `merge_noclear`
now goes red but **`sep_narrow` stays green** (§2 A1-3, §8). Two of my own
plants stay green too (`yield_kept`, `no_conv`), explained there.

| | before (`6317cea4`) | after (`20afac4b`) |
|---|---|---|
| a rival pushed to its furthest (up to 40 texels off its line) | jumps ~61 texels across the road | worst step 0.49 texel beyond its speed |
| rival-rival contact ticks, GRAND FINAL slowed pole (the pass test's race) | 17 (pairs) | 0 |
| rival-rival contact ticks, 48 whole races | 0 (in the 28 audit-1 instrumented) | 0 in all 48 |
| longest give-way, slowed-pole races | 848 ticks (14 s) | 24 |
| US_PASSN = passes that got by | 2 ≠ 1 | 1 = 1 |
| the stock car with the sweep's driver | 2nd on all 12 | 2nd on all 12 (both consoles) |
| worst whole-race frame NTSC / PAL | 239 / 288 | 240 / 289 |
| worst frame found (start into the merging field, PAL) | 291 of 312 | 293 of 312 (93.9 %) |
| dearest race tick (start's merges) / mid-race, NTSC | 104 / 84 | 105 / 85 |
| suites | 310 passed | 312 passed |

## 1. What changed

| where | what |
|---|---|
| `engine/features/fgt_race/fgt_lines.asm` `fgtl_maneuver` (:1660–1682) | A1-0: the offset is `abs(size) * curve` (unsigned) shifted `>> 2`, THEN signed. Was `fgtl_qmul(size)` (the product negated for a negative size) then an arithmetic shift: a product past 32,767 came back with the wrong sign |
| `fgt_lines.asm` after `fgtl_bump` (:1837–1842) | A1-0: `.assert FGT_LN_ROOM / 64 + FGT_LN_DMAX < 256` — the furthest a push can leave a car off its own line fits the byte multiply |
| `tools/fgt/lines_bake.py` (`FGT_LN_DMAX`) | the bake emits the largest absolute offset of any line or lane on any circuit: 49 quarter texels (12.25 texels). The blobs are byte-identical to the rollout's |
| `fgt_lines.asm` `fgtl_seek` / new `fgtl_inway` (:2114–2273) | A1-1: a car sees (a) a car LEVEL with it (same station, further into it — or as far and further up the grid) in its strip; (b) level or 1–2 stations ahead in ANOTHER strip, on a line that comes within 15 texels of its own in fewer than `FGT_LN_CONV` = 6 cells (the bake's pair window; the same line = one of them is off it, going back). CF_FOL gains `FL_BACK` (level, or a station behind on a meeting line: three quarters of that car's speed) and `FL_CONV` (another strip: follow only, no pass) |
| `fgt_lines.asm` `fgtl_tick` `@fol` (:1147–1190) | the `FL_BACK` speed (that car's speed less a quarter of it) |
| `fgt_lines.asm` `fgtl_form` | keeps a `FL_BACK` seek set (does not overwrite it with its own `FL_CLOSE`) |
| `fgt_lines.asm` `fgtl_pass` `@passing` … `@home` (:2695–2827) | A1-2: a yield that has dropped back (three stations behind; a merge's two, or three ahead) clears `PS_YIELD` and sets `PS_BACK`: no longer held under the passed car's speed, it follows whoever is in its way and goes home when its own line's strip is clear two stations either way (`fgtl_clearm`; a car further ahead on it is followed). Every pass state (passing, yielding, back) runs `fgtl_seek` on its turn. A car already on its own line (a slower car that let a quicker one by at the start) is simply done (`fgtl_homed`); before, it switched to its own line, its offset stayed 0, and it sat in `PS_HOME` with nothing to end it (found by reading, not seen in a run) |
| `fgt_lines.asm` new `fgtl_homed` (:1700–1716) | A1-9: ends a pass, merge or give-way; `US_PASSN` counts only a pass that got four stations clear of the passed car (`PS_GOT`) — not one dropped back from, not a merge, not a give-way |
| `fgt_lines.asm` new `fgtl_reach` (:2274–2327), `FGT_LN_PASS_WIN` 20 → 12 | A1-4: a pass begins only if the window W is long enough to get by in at the pace d it has over the other car: `(d / 4) * (W - 8) >= (gap + 4) * pace / 8` (one byte multiply, on a car's turn, only when a quicker car has a line to pass on); W ≥ 12 cells (was a flat 20) |
| `fgt_lines.asm` | A1-11: `; WIDTH-RISK:` on `fgtl_pace`'s and `fgtl_here`'s multiply windows (and `fgtl_reach`'s); A1-12: `WPST` → `WS`; the `fgtl_qmul` / `fgtl_dn` / `fgtl_place` range comments (`< 256`, not `<= 127`) |
| `tools/fgt/field_sweep.py` | A1-12: the cut correction's comments no longer name `fgtr_line` / `AI_CUT` |
| `tools/fgt/rival_cost.py` | A1-10: a frame's rivals' stamps count only when they fall inside that frame's own race-tick window (stamps 0..1); it prints the racing frame and race tick of the worst |
| `tools/fgt/lines_watch.py` | A1-3: `kernel_contacts()` reads contact from the kernel's own hold; `watch()` reports kernel contacts, yields, crawl spans and every pass the kernel began with how it ended; `push_max()` (A1-0) |
| `tests/test_forge_gt_lines.py` | A1-3: the start and pass tests read contact from the kernel; A1-9: `US_PASSN` = passes that got by; new: the furthest push (A1-0), no crawl (A1-2) |
| `docs/fgt/design.md`, `docs/audit/forge_gt-lines-impl.md`, `docs/fgt/HANDOFF.md` | the rules as they now are; A1-10's false claim corrected; A1-13's ceiling |

Cost per tick of what was added (all on a car's turn, one tick in four,
and only where a car is near): `fgtl_inway` per other car (a gap, an across,
and for a car level or 1–2 ahead in another strip a window byte); `fgtl_reach`
one byte multiply when a quicker car has a line to pass on; the `FL_BACK`
speed two shifts. Measured in §4: the rivals' mean 31.8 → 32.2 lines a tick
(NTSC, STREET CUP 3, sweep), the dearest race tick 104 → 105.

## 2. Per finding

### A1-0 (HIGH) — the teleport: FIXED (the arithmetic made safe; the reachable range proven and asserted)

**Which fix, and the range.** The arithmetic, not the push: the push is
left bounded as it was (28 texels from the centre line, `FGT_LN_ROOM`;
A1-6, the push onto the grass or a wall, is out of scope), and the
maneuver's product is made correct for every offset that bound allows.
The reachable range: a push moves CF_LAT only while |line offset + LAT|
stays under ROOM, so |LAT| < 28 + |line offset| ≤ 28 + 12.25 = **40.25
texels = 161 quarter texels** (`FGT_LN_DMAX` = 49 quarter texels, the
largest |offset| of any line or lane on any of the six circuits, now
emitted by the bake). A switch of line starts from LAT 0 and adds two lines'
difference (≤ 98 quarter texels); a maneuver only shrinks |LAT|. The
rejoin's size CF_ML0 = LAT >> 6 is therefore ≤ 161 < 256: one byte for the
hardware multiplier. `fgtl_maneuver` now forms |ML0| × curve (≤ 161 × 255 =
41,055, unsigned), shifts it `>> 2`, and only then puts the sign on
(`fgt_lines.asm:1660–1682`); before, `fgtl_qmul` negated the 16-bit product
for a negative size and the caller shifted it as signed, so any |ML0| ×
curve ≥ 32,768 (|ML0| > 128, a car more than 32 texels off its line) came
out on the other side of the road. `.assert FGT_LN_ROOM / 64 + FGT_LN_DMAX
< 256` (`:1842`) fails the build if a future bake or a wider ROOM breaks the
bound. `fgtl_dn` and `fgtl_place` (the offset placed along the right of
travel) already took a byte of up to 255; their comments said 127 and now
say < 256. The run table is indexed by min(|M|, 127): a move of more than
32 texels takes the 512-texel run (its steepest slope at 40 texels is
0.12, inside FIRM's 0.13).

**Before / after** (`lines_watch.push_max`, scratch `pushmax.py`: the player
parked off the circuit; the slowest rival (WIDE) and the pole car (INSIDE),
each put where a push toward either side leaves a car at the most —
the offset from the centre a sixteenth inside ROOM — with the contact hold
a push leaves; every tick from there until it is back on its line):

| circuit (event) | car, side | off its line | before: worst world step beyond its speed in a tick / offset change per texel run | after |
|---|---|---|---|---|
| GRAND CIRCUIT (5) | 1 WIDE, right | 35.9 | **60.8 texels / 21.2** | 0.20 / 0.21 |
| | 1 WIDE, left | 18.2 | 0.34 / 0.14 | 0.26 / 0.14 |
| | 5 INSIDE, right | 16.2 | 0.08 / 0.13 | 0.08 / 0.13 |
| | 5 INSIDE, left | 33.4 | **61.0 / 21.8** | 0.07 / 0.18 |
| SUNSET BAY (0) | 1 WIDE, right | 37.2 | **61.7 / 29.1** | 0.10 / 0.22 |
| | 1 WIDE, left | 18.9 | 0.16 / 0.14 | 0.23 / 0.14 |
| | 5 INSIDE, right | 39.9 | **61.6 / 29.1** | 0.49 / 0.21 |
| | 5 INSIDE, left | 37.9 | **61.7 / 29.2** | 0.34 / 0.14 |

(After: back on its line in 92–212 ticks. The per-tick offset change
exceeds the curve's 0.13 only by the curve table's quantisation — a tick
steps one or two of its 256 entries; over any 3 ticks the slope is ≤ 0.13.)
The GRAND FINAL `brake` race (audit-1's teleport case) re-run on the
remediated build: the player shoves the leader to **35.5 texels** off its
line, it rejoins from the grass with no jump (no step over 24 texels in any
frame of the race), and the `brake` driver still wins, by 3.27 s (audit-1:
3.23 s, through the teleport).

**Test:** `test_a_rival_pushed_as_far_as_a_push_goes_rejoins_without_a_jump`
(new): four circuits (GRAND CIRCUIT, SUNSET BAY, PINE RIDGE, NEON HARBOR),
the WIDE and INSIDE rivals, both sides; reads every tick's CAR_X/FX,
CAR_Y/FY and CF_LAT: offset change ≤ 0.25 texel a texel run, world step ≤
its speed + 1 texel, back on its line within 6 s, and at least one push past
34 texels. Plant `rejoin_overflow` (the size's absolute value skipped,
`bpl` → `bra`): **red** — `event 5 car 1 side -1: offset -18.44 -> -45.57 in
a tick at 2.58 texels a tick`.

### A1-1 (HIGH) — rivals level on converging lines: FIXED

`fgtl_seek` (`:2132`) now calls `fgtl_inway` (`:2197`) for each other rival:
(a) **level** (same station) cars count, the one further into the station
ahead (as far: the one further up the grid) — the car behind it follows it
at three quarters of its speed (`FL_BACK`, `fgtl_tick` `@fback` `:1170`);
(b) a car **level or 1–2 stations ahead in another strip** whose line comes
within 15 texels of this car's in fewer than `FGT_LN_CONV` = 6 cells (the
bake's passing window for that pair of lines, a table byte; the same line:
one of them is off it and going back) is followed — level or a station
behind it at three quarters of its speed, further at its speed — and never
passed (`FL_CONV`). Every pass state now runs `fgtl_seek` on its turn
(passing, giving way, waiting to go home) as a maneuver already did. Cost:
`fgtl_inway` per other car on a car's turn (one tick in four): a gap, an
across, and for a car level or near in another strip one window byte.

**Before / after** (the pass test's own scenario: GRAND FINAL, the player
parked, the pole cut to 3.5 texels a tick; contacts from the kernel's
contact hold, `lines_watch.kernel_contacts`, attributed to a pair when both
rivals' holds re-arm within a push of touching):

| scenario | rival-rival contact ticks (pairs) | order changes held 2 s | US_PASSN / kernel passes that got by |
|---|---|---|---|
| GRAND FINAL, pole 3.5 — before | **17** (cars 2 and 5, ticks 7600–7693; audit-1 counted 34 car-ticks) | 7 | 2 / 1 |
| — after | **0** | 8 | 1 / 1 |
| GRAND FINAL, pole 3.0 — after | 0 | 4 | 1 / 1 |
| STREET CUP 3 (same circuit), pole 3.5 — before / after | 0 / 0 | 0 / 0 | 2 / 0 → 0 / 0 |
| ROOKIE CUP 1, pole 3.0 — after (before: 1 change, PASSN 3) | 0 | 1 | 1 / 1 |
| WORLD GP 1, car 4 3.25 — after (before: 3, PASSN 1) | 0 | 3 | 1 / 1 |

In the 48 whole races and the `brake` GRAND FINAL on the remediated build
(§3): **0 rival-rival contact ticks** in every one (and 0 contacts the
kernel registered that no car was near).

### A1-2 (HIGH) — a yielding rival crawls: FIXED

A yield ends its hold under the passed car's speed as soon as it has
dropped back (three stations behind it; a start merge's two, or three
ahead): `@dropped` (`:2767`) clears `PS_YIELD` and sets `PS_BACK`; from then
the car follows whoever is in its way (`fgtl_seek`) at that car's speed and
goes home as soon as its own line's strip is clear two stations either way
(`fgtl_clearm` — a car further ahead on its line is followed, not waited
for). Before, the yield's cap (the passed car's speed less a texel a tick,
never under 1.5) lasted until the strip was clear from three behind to five
ahead — and the passed car, three to five ahead on that very strip, kept it
taken. A car that had let a quicker one by at the start (already on its own
line) is simply done (`fgtl_homed`): before, its "move home" was a switch
onto the line it was on, its offset stayed 0, nothing ran, and it sat in
`PS_HOME` — where `fgtl_pass` returns at once — with a stale `CF_FOL`,
until a contact cleared it (found by reading the code; not met in a run).

| scenario | longest span giving way (ticks): before → after | longest crawl (ticks more than a texel a tick under its pace and every car ahead, not gaining speed, on the road, free of contact): after |
|---|---|---|
| STREET CUP 3, pole 3.5 | **848** (car 4, 14.1 s) → 4 | 1 |
| GRAND FINAL, pole 3.5 | **632** (car 4) → 24 | 1 |
| 48 whole races | (audit-1: up to 192 ticks, 103 of them at 1.5 texels a tick, STREET CUP 1 pack) → at most 32 | at most 1 |

**Test:** `test_a_rival_held_up_never_crawls` (new; the pass test's race):
reads every rival's CAR_SPD, CF_TGTE and the speeds of the cars up to eight
stations ahead every tick, and CF_PASS's yield bit: no crawl over 90 ticks,
no give-way over 180 ticks. Plants: `yield_never_dropped` (a pass's yield
never released, `cmp #3` → `cmp #127`): **red** (`rival 4 crawled 184 ticks
under its pace and the cars ahead`); `kernel_reverted` (the rollout's
`fgt_lines.asm` from `d681a89f`): **red** (`rival 4 crawled 104 ticks`).
`yield_kept` (`PS_YIELD` left on when `PS_BACK` is set, so the cap lasts
until home): green — with the home check now the 2-either-way window the
car is home within a few ticks of dropping back, so the cap's extra time is
not a crawl; the plant does not reproduce the defect.

### A1-3 (HIGH) — the tests could not see contact: FIXED

`lines_watch.kernel_contacts(prev, cars, dt)` reads each rival's CF_HIT —
re-armed to `FGT_LN_HIT` by `fgtl_bump` on every tick `fgtr_collide` finds
it touching a car, counted down once a tick — and calls a rival in contact
when its hold is higher than its count-down allows; a pair when both were
re-armed with their boxes within a push of touching (`R + 3`), the player
when it is that near, otherwise "unattributed". `watch()` (the pass test)
and `race_start()` (the start test) read contact through it; the frame-end
box overlap is kept only as `overlap_rr` for comparison (0 in every run,
whatever the contacts). The pass test also requires every pass to begin
onto a strip clear of every other rival from 3 stations behind to 5 ahead,
and the start test every move from a lane across to a line to begin with
that line's strip clear of the rivals within two stations — as the kernel
reads where a car is (its line's offset at its station plus its own offset,
within `FGT_LN_SEP` less a texel), in the clean starts AND in the starts
with the sweep's driver in the pack.

Why that last part: on the remediated kernel a merge or pass made without
its clear check no longer always ends in contact (a car level with another
now drops behind it), so contact alone does not catch the two plants
audit-1 left green. And in the clean starts (the player at rest behind the
field) the clear check seldom binds: probed with the merge check disabled,
every crossing on SUNSET BAY had the nearest rival 3 stations away, outside
the check's window (on PINE RIDGE one did not: the plant's red run). With
the sweep's driver in the pack the field is bunched: the disabled check
lets rival 2 take its line with rival 3 two stations ahead on it (SUNSET
BAY and a second circuit) and rival 3 with rival 2 two behind; the working
kernel waits (scratch `merge_probe2_*.log`). So the start test reads both
kinds of start.

**Plants** (each a one-line change in a fresh copy of the tree, `make`,
the named tests in one pytest process with its own `SF_MESEN_HOME`, the
file restored, the clean md5 `20afac4b…` re-checked):

| plant | the one change (`fgt_lines.asm`) | test(s) | result | restored |
|---|---|---|---|---|
| `rejoin_overflow` | `fgtl_maneuver`: the size's `bpl :+` → `bra :+` (a negative size goes into the multiply signed: the overflow back) | the furthest-push test | **red**: `event 5 car 1 side -1: offset -18.44 -> -45.57 in a tick at 2.58 texels a tick (tick 1879)` | `20afac4b…` clean |
| `merge_noclear` (audit-1's) | the lane branch's `bcs @mclear` → `bra @mclear` (a car crosses from its lane to its line whoever is on that strip) | the start test | **red**: `track 1, the player at rest: a rival left its lane for a line whose strip was taken … [(214, 1, 2, [(2, 2, 0.8)])]` | clean |
| `sep_narrow` (audit-1's) | `FGT_LN_SEP = 14 * 16` → `6 * 16` | the pass, no-crawl and start tests | **green** (`3 passed`) — see below | clean |
| `passn_abort` | `@back`'s `lda #0` → `lda #PS_GOT` (a pass dropped back from is counted) | the pass and no-crawl tests | **red**: `US_PASSN 2, but 1 of the kernel's passes got by` | clean |
| `yield_never_dropped` | `@yielding`'s `cmp #3` → `cmp #127` (a pass's give-way never ends) | the pass and no-crawl tests | **red**: `rival 4 crawled 184 ticks under its pace and the cars ahead`; `only 0 changes of order` | clean |
| `yield_kept` | `@dropped`'s `and #.loword(~PS_YIELD)` → `and #$FFFF` (the cap kept until home) | the pass and no-crawl tests | green (`2 passed`): the home check releases it within a few ticks — not a crawl | clean |
| `no_conv` | `FGT_LN_CONV = 6` → `0` (no converging-line rule) | the pass and no-crawl tests | green (`2 passed`): in this scenario the level rule alone keeps the cars apart | clean |
| `kernel_reverted` (not one line: the rollout's whole `fgt_lines.asm`, `d681a89f`) | — | the pass and no-crawl tests | **red**: `US_PASSN 2, but 1 of the kernel's passes got by`; `rival 4 crawled 104 ticks` | clean |

On the first run of the two auditor plants (before the strip-clear checks
were added to the tests, contact alone) both stayed green: on this kernel
neither ends in contact in the tested scenarios. With the clear checks,
`merge_noclear` is red; **`sep_narrow` stays green — a deviation from the
brief, left open.** Why: on this kernel `FGT_LN_SEP` is no longer the only
guard. In `fgtl_seek` a car 6–14 texels across from another, which a
narrowed SEP no longer counts as "the same strip", falls into the new
converging-line branch (the same line, or lines within 15 texels of each
other: window 0) and is followed just the same; SEP is still the width the
merge and pass clear checks use, and the tests read those checks at 14
texels — but in the twelve starts and the slowed-pole race no merge or pass
began with a rival 6–13 texels from its target strip within the window, so
the narrowed check never let one through. A scenario built to put a rival
at that distance (placed by hand) would be needed; not made.

### A1-4 (MEDIUM) — rivals almost never pass: MEASURED; the passing rule made to use the windows by speed (`fgtl_reach`)

**Passes per event** (order changes between two rivals along the lap held
two seconds / `US_PASSN`; before = audit-1's races on `6317cea4`, after =
this build; sweep driver, NTSC / PAL):

| event | before | after |
|---|---|---|
| ROOKIE CUP 1 … STREET CUP 3, PRO TROPHY 2, PRO TROPHY 3, WORLD GP 1, WORLD GP 2, GRAND FINAL | 0 changes on either console; US_PASSN 1 / 1 on STREET CUP 1, PRO TROPHY 3, WORLD GP 2 (each an abandoned pass, A1-9) | 0 changes; US_PASSN 0 |
| PRO TROPHY 1 | 2 / 2 changes (cars 1 and 2, after the player disturbed them); US_PASSN 1 / 1 | 2 / 2 changes (the same pair); US_PASSN 0 |
| pack driver (NTSC): STREET CUP 1 / STREET CUP 3 / WORLD GP 2 | 2 / 0 / 4 changes; US_PASSN 2 / 1 / 3 | 0 / 0 / 0; 0 / 0 / 0 |

And the measure that says whether a pass was *needed*: the ticks a rival
spent following a car further down its grid (slower by design) — **0 in
all 48 races**. In the twelve events as designed (grids in pace order, the
pace gaps 1.5–3 %), no rival is ever held up behind a slower one, so there
is no pass to make; the pack driver's barging no longer leaves the WIDE
pair swapping places (it did on two).

**When a pass is needed** (a car cut far below its pace — the slowed-pole
scenarios above): every pass the kernel began on the remediated build got
by, but one per scenario; before, GRAND FINAL had one of two abandoned and
STREET CUP 3 both abandoned (and one crawled 14 s). Behind a pole slowed to
3.5 texels a tick on GRAND CIRCUIT the field of STREET CUP 3 still never
gets by: that pole is slower only on the straights (0.24 texel a tick under
the next car), quicker through the bends, and the next car is barely
quicker over a lap — a pass would need a window of ~56 cells at that
speed difference. The rule added, `fgtl_reach` (`:2287`): a pass begins only
when the window W (cells) is long enough to get by in at the pace d it has
over the other car, `(d/4) × (W − 8) ≥ (gap + 4) × pace / 8`, with a floor
of 12 cells (was a flat 20). A much quicker car (d ≥ ~1.1 texel a tick) now
takes a shorter window than before; a barely quicker one no longer begins a
pass it cannot finish (each such pass had ended in a drop back: four in a
lap of STREET CUP 3 on the build before this rule, one after). Cost: one
byte multiply, on a car's turn, only when a quicker car has a line to pass
on. **Not done:** making passes happen between rivals of the designed pace
gaps — that needs pace overlap designed into the fields (or passing lines
that are quicker than the line they leave), the owner's call (A1-4's own
"action", left there).

### A1-9 (LOW) — US_PASSN counts aborts: FIXED

`US_PASSN` is counted in `fgtl_homed` (`:1705`) only when the pass got four
stations clear of the passed car (`PS_GOT`, set on that branch in
`@passing` and in `@back`), never for a merge, a give-way or a pass dropped
back from. The pass test now asserts `US_PASSN` equals the kernel's passes
that ended with the passer ahead of the passed car (`watch()` follows every
CF_PASS episode on a line). Plant `passn_abort` (`@back`'s `lda #0` →
`lda #PS_GOT`: a dropped pass counted): **red** — `US_PASSN 2, but 1 of the
kernel's passes got by`. The rollout's kernel (`kernel_reverted`): red, the
same message.

### A1-10 (HIGH, a false claim) — "the rivals' worst tick 183 lines": CORRECTED

The 183 (NTSC) / 119 (PAL) was a stale pair of profiling stamps on the
race's first frame (left from the setup frame; that frame's race tick is 5
lines) — confirmed on this build's profiling copy: `prof_probe.py` still
shows the race's first frame (tick 200) with "rivals 183, race tick 5".
`tools/fgt/rival_cost.py` now counts a frame's rivals' stamps only inside
that frame's own race-tick window and prints where the worst one is. The
measured worst (§4): the race tick **105 lines** NTSC at the start's merges
(the rivals 80–81 of it), mid-race **85** (the rivals 62) — audit-1 found
104 / 84 on the rollout's build. Corrected in `docs/fgt/design.md` §5 and
§8, `docs/audit/forge_gt-lines-impl.md` §6 (in place, struck through with
the correction beside it) and `docs/fgt/HANDOFF.md` §3.

### A1-11, A1-12 (LOW): DONE

`; WIDTH-RISK:` on the multiply windows of `fgtl_pace` and `fgtl_here` (and
the new `fgtl_reach`); `make width-check`: `width_lint: 0 finding(s) across
288 file(s)`. Stale comments: `fgt_lines.asm` "lines_bake.py's WPST" →
"WS"; `tools/fgt/field_sweep.py:68,99` no longer name `fgtr_line` /
`AI_CUT` (the cut correction is the driver's own, kept from the old AI).

### A1-13 (LOW) — the frame ceiling: RE-MEASURED

The true worst found: **PAL 293 of 312 (93.9 %)** — PINE RIDGE (ROOKIE CUP
2), car 2, B + LEFT held from the green into the merging field, the PAL
frame phase poked to 2; the region probe's B + LEFT with SELECTs reaches the
same 293 (audit-1: 291). Under 95 % (296.4) by 3.4 lines. §4 has the rest.

### Out of scope, left recorded

A1-5 (rivals never defend), A1-6 (a push onto the grass or a wall — this
build: STREET CUP 2 with the sweep's driver, car 2 leaned on for 33 contact
ticks to 27 texels off its line, 187 ticks on the grass; the GRAND FINAL
`brake` race, the leader 173), A1-7, A1-8, A1-14, A1-15: no behaviour
changed for them.

## 3. The twelve events on the remediated build

48 whole races (twelve events × the sweep's driver and the pack driver ×
NTSC and PAL; scratch `races.py`, every frame, the event's stock class car,
no parts), plus `tools/fgt/field_sweep.py E --laps` on all twelve (NTSC).
Contact from the kernel's hold; off-road from the floor under the car (the
map, not CAR_SURF); a rescue = a step of more than 24 texels in a frame.

| event | console | driver | place | leader ahead (s) / won by (s) | US_PASSN | order changes held 2 s | rival-rival contact (kernel) | unattributed | rival ticks off road | on a wall | rescues | held behind a slower car (ticks) | longest yield (ticks) | longest crawl (ticks) | worst frame before / after flag | dropped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ROOKIE CUP 1 | ntsc | sweep | 2 | +0.53 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 224 / 162 | 0 |
| ROOKIE CUP 1 | ntsc | pack | 3 | +0.92 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 219 / 189 | 0 |
| ROOKIE CUP 1 | pal | sweep | 2 | +0.53 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 260 / 208 | 0 |
| ROOKIE CUP 1 | pal | pack | 2 | +0.93 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 258 / 227 | 0 |
| ROOKIE CUP 2 | ntsc | sweep | 2 | +0.93 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 215 / 160 | 0 |
| ROOKIE CUP 2 | ntsc | pack | 2 | +1.05 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 216 / 154 | 0 |
| ROOKIE CUP 2 | pal | sweep | 2 | +0.92 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 262 / 209 | 0 |
| ROOKIE CUP 2 | pal | pack | 2 | +1.02 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 261 / 195 | 0 |
| ROOKIE CUP 3 | ntsc | sweep | 2 | +0.32 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 223 / 158 | 0 |
| ROOKIE CUP 3 | ntsc | pack | 2 | +1.00 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 226 / 170 | 0 |
| ROOKIE CUP 3 | pal | sweep | 2 | +0.70 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 272 / 191 | 0 |
| ROOKIE CUP 3 | pal | pack | 2 | +1.00 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 289 / 205 | 0 |
| STREET CUP 1 | ntsc | sweep | 2 | +0.50 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 220 / 164 | 0 |
| STREET CUP 1 | ntsc | pack | 2 | +0.45 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 220 / 164 | 0 |
| STREET CUP 1 | pal | sweep | 2 | +0.50 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 286 / 208 | 0 |
| STREET CUP 1 | pal | pack | 2 | +0.42 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 272 / 195 | 0 |
| STREET CUP 2 | ntsc | sweep | 2 | +0.92 | 0 | 0 | 0 | 0 | 187 | 0 | 0 | 0 | 0 | 1 | 221 / 183 | 0 |
| STREET CUP 2 | ntsc | pack | 2 | +0.90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 220 / 161 | 0 |
| STREET CUP 2 | pal | sweep | 2 | +1.07 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 285 / 199 | 0 |
| STREET CUP 2 | pal | pack | 2 | +0.97 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 273 / 205 | 0 |
| STREET CUP 3 | ntsc | sweep | 2 | +1.12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 216 / 154 | 0 |
| STREET CUP 3 | ntsc | pack | 2 | +0.72 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 217 / 158 | 0 |
| STREET CUP 3 | pal | sweep | 2 | +0.52 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 273 / 186 | 0 |
| STREET CUP 3 | pal | pack | 1 | won by 0.12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 272 / 194 | 0 |
| PRO TROPHY 1 | ntsc | sweep | 2 | +1.33 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 24 | 1 | 217 / 150 | 0 |
| PRO TROPHY 1 | ntsc | pack | 2 | +0.12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 1 | 225 / 167 | 0 |
| PRO TROPHY 1 | pal | sweep | 2 | +0.40 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 24 | 1 | 270 / 211 | 0 |
| PRO TROPHY 1 | pal | pack | 2 | +0.15 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 | 1 | 269 / 219 | 0 |
| PRO TROPHY 2 | ntsc | sweep | 2 | +0.93 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 228 / 177 | 0 |
| PRO TROPHY 2 | ntsc | pack | 2 | +0.88 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 217 / 173 | 0 |
| PRO TROPHY 2 | pal | sweep | 2 | +0.93 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 275 / 215 | 0 |
| PRO TROPHY 2 | pal | pack | 2 | +0.90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 274 / 220 | 0 |
| PRO TROPHY 3 | ntsc | sweep | 2 | +1.15 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 224 / 160 | 0 |
| PRO TROPHY 3 | ntsc | pack | 2 | +1.13 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 230 / 156 | 0 |
| PRO TROPHY 3 | pal | sweep | 2 | +1.15 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 272 / 196 | 0 |
| PRO TROPHY 3 | pal | pack | 2 | +1.17 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 32 | 1 | 268 / 204 | 0 |
| WORLD GP 1 | ntsc | sweep | 2 | +0.87 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 218 / 167 | 0 |
| WORLD GP 1 | ntsc | pack | 2 | +0.73 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 226 / 179 | 0 |
| WORLD GP 1 | pal | sweep | 2 | +0.90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 272 / 210 | 0 |
| WORLD GP 1 | pal | pack | 2 | +0.75 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 1 | 272 / 214 | 0 |
| WORLD GP 2 | ntsc | sweep | 2 | +0.73 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 220 / 172 | 0 |
| WORLD GP 2 | ntsc | pack | 2 | +0.72 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 240 / 188 | 0 |
| WORLD GP 2 | pal | sweep | 2 | +0.75 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 272 / 229 | 0 |
| WORLD GP 2 | pal | pack | 2 | +0.67 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 273 / 217 | 0 |
| GRAND FINAL | ntsc | sweep | 2 | +0.65 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 215 / 156 | 0 |
| GRAND FINAL | ntsc | pack | 2 | +0.58 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 227 / 159 | 0 |
| GRAND FINAL | pal | sweep | 2 | +0.77 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 274 / 191 | 0 |
| GRAND FINAL | pal | pack | 2 | +0.60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 1 | 270 / 198 | 0 |

262 lines: worst before the flag 240 (91.6 %, WORLD GP 2 noline); after 189 (ROOKIE CUP 1 noline); races 24

312 lines: worst before the flag 289 (92.6 %, ROOKIE CUP 3 noline); after 229 (WORLD GP 2 sweep); races 24


`field_sweep.py --laps` (the tool of record, NTSC): the stock car **2nd on
all twelve**, the leader ahead at its flag by 0.53, 0.93, 0.32, 0.50, 0.92,
1.12, 1.33, 0.93, 1.15, 0.87, 0.73, 0.65 s (the rollout's: 0.53, 0.93,
0.32, 0.52, 0.95, 1.12, 1.33, 0.93, 1.15, 0.82, 0.68, 0.65) — the races
above to the hundredth. PAL: 2nd on all twelve too. No field was
redesigned: the catalogue is unchanged, `test_every_field_is_the_designers_
own` green, every grid in its parked pace order
(`test_every_field_is_on_the_grid_in_its_measured_pace_order` green, in
race_rules' 22). The pack driver: 2nd or 3rd on eleven NTSC, and 1st on
STREET CUP 3 PAL by 0.12 s; it no longer wins STREET CUP 1 (2nd, +0.45 s):
the rivals no longer swap places in front of it.

## 4. Frame cost

Budget 95 %: 248.9 of 262 lines (NTSC), 296.4 of 312 (PAL).

| | NTSC | PAL |
|---|---|---|
| 48 whole races, before the flag (worst) | **240** (91.6 %), WORLD GP 2, pack — before: 239 | **289** (92.6 %), ROOKIE CUP 3, pack — before: 288 |
| after the flag | 189 (ROOKIE CUP 1, pack) | 229 (WORLD GP 2, sweep) |
| the start into the merging field, B + LEFT / RIGHT held from the green (scratch `fscan.py`: PINE RIDGE and WORLD GP 2, the stock car and car 2, the PAL frame phase 0–4; 19 runs) | 223 | **293** (93.9 %) PINE RIDGE car 2 B + LEFT phase 2; 292 B + RIGHT phase 2; the rest 260–283 — before: 291 |
| the region probe (B + LEFT with SELECT rescues, PINE RIDGE; asel / apress on three more) | 238 | 293 |
| dropped frames | 0 | 0 |

**What a tick costs** (the profiling build of this tree, md5 `e6286394…`;
STREET CUP 3 whole race, the sweep's driver; `prof_probe.py`,
`rival_cost.py`):

| | NTSC | PAL |
|---|---|---|
| the rivals, mean a tick (before: 31.8 / 29.8) | 32.2 | 30.2 |
| race tick + sound, mean (before: 55.5 / 61.5) | 56.0 | 62.1 |
| the dearest race tick: the start's merges, 1.4–2.3 s after the green, all five rivals mid-move from lane to line (before: 104, rivals 80) | **105** (race ticks 283 and 339; the rivals 80–81) | 155 (two ticks) |
| mid-race worst: all five stepping a station on one tick (before: 84, rivals 61) | **85** (race tick 2815; the rivals 62) | — |
| `rival_cost.py`'s worst, stale stamps dropped | 81 (race tick 339) | GRAND FINAL pack: 68 (race tick 312) |

## 5. PAL / NTSC

Tick-for-tick identical: `test_a_race_is_tick_for_tick_the_same_on_either_console`
green (in the lines module), `test_forge_gt_region.py` 11 passed, and audit-
1's method (scratch `e6_region.py`: the whole cars block compared after
every frame, presses on the same ticks) on four races — ROOKIE CUP 1 asel,
PINE RIDGE aleft, NEON HARBOR apress, GRAND CIRCUIT asel — 1,251 common
ticks each, **0 differing**.

## 6. Suites and gates

One pytest process per module, each its own `SF_MESEN_HOME`, on the tree's
build `20afac4b…`:

| module | pytest's last line |
|---|---|
| test_forge_gt_frontend.py | `31 passed in 2134.75s (0:35:34)` |
| test_forge_gt_race_view.py | `26 passed in 2245.55s (0:37:25)` |
| test_forge_gt_tuning.py | `22 passed in 3456.99s (0:57:36)` |
| test_forge_gt_race_rules.py | `22 passed in 7528.62s (2:05:28)` |
| test_forge_gt_audio.py | `7 passed in 1809.96s (0:30:09)` |
| test_forge_gt_region.py | `11 passed in 4460.50s (1:14:20)` |
| test_forge_gt_lines.py | `10 passed in 5073.94s (1:24:33)` |
| test_fgt_tools.py | `13 passed in 1731.56s (0:28:51)` |
| test_fgt_cars_convert.py | `16 passed in 102.87s (0:01:42)` |
| test_fgt_sky_convert.py | `30 passed in 109.54s (0:01:49)` |
| test_fgt_ui_convert.py | `20 passed in 65.68s (0:01:05)` |
| test_fgt_show_convert.py | `60 passed in 186.45s (0:03:06)` |
| test_fgt_tracks.py | `44 passed in 442.44s (0:07:22)` |
| **total** | **312 passed, 0 failed** (the rollout's 310 + the two new lines tests) |

(race_view's first run on this ROM had two failures — the projection test
and the brake-lamp test, both from this kernel's traffic, §7 — fixed in the
tests and the module re-run whole: the line above. The lines module was
re-run whole after its last change.)

Gates, `make <gate>`, exit status and summary line:

| gate | exit | summary |
|---|---|---|
| width-check | 0 | `width_lint: 0 finding(s) across 288 file(s)` |
| tick-check | 0 | `tick_lint: 0 NEW finding(s) across 919 file(s); 352 held by the baseline` |
| time-check | 0 | `no_wallclock: 0 NEW finding(s) across 341 file(s); 0 grandfathered by the baseline` |
| cleanroom | 0 | `cleanroom: clean (name tripwire only — NOT a completeness guarantee)` (1385 text files) |
| map-check | 0 | `map_lint: 0 NEW finding(s) across 341 file(s); 1603 accessor call site(s) examined, 0 baselined` |
| register | 0 | `register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction` |
| rail-registered | 0 | `rail-registered OK: 43 rail(s) under game/ present at all 10 sites` |
| `make microzero racer` | 0 | `008b19045c002c1026f87696e9350472`, `c6021c66b674d3a88c89db16f4708c26` — unchanged |

The build is deterministic: every fresh copy of the tree made for the plants (no `build/`, nine)
each built `20afac4b9004a94392d6bafc290681d6`.

## 7. Tests: what each new or changed one reads

| test | new / changed | reads | state cycles |
|---|---|---|---|
| `test_forge_gt_lines.py::test_a_rival_pushed_as_far_as_a_push_goes_rejoins_without_a_jump` | new (A1-0) | CAR_X/FX, CAR_Y/FY, CF_LAT, CAR_SPD every tick | held → rejoin → on its line; four circuits, two cars, both sides |
| `…::test_the_field_leaves_the_grid_on_its_lanes_and_takes_its_lines_in_turn` | changed (A1-3) | contact from every rival's CF_HIT (`kernel_contacts`); each lane → line move against every rival's CF_D16 + CF_LAT and CF_ST; positions across the road as before | 20 s clean starts and 12 s starts with the sweep's driver, six circuits |
| `…::test_passes_are_made_on_another_line_without_touching` | changed (A1-3, A1-9) | contact from CF_HIT; US_PASSN against every CF_PASS episode's end (the order along the lap from CF_LAP/ST/SF); each pass start's target strip; the floor under both cars | a lap of a slowed-pole race |
| `…::test_a_rival_held_up_never_crawls` | new (A1-2) | CAR_SPD, CF_TGTE, the speeds of the cars ahead, CF_PASS's yield bit, CF_HIT, the floor | the same race |
| `test_forge_gt_race_view.py::test_rivals_are_drawn_where_the_camera_projects_them_and_at_the_right_size` | changed | as before, and the car's slot state (`ES_FGT_CS` held / wanted frame): a car waiting for its upload is checked against the tier its slot holds; such placements ≤ 5 % | (found: one frame of a rival drawn from its stale tier-0 slot when it came back into the picture after the camera swung — `fgt_cars.asm`'s design: "a car waiting for its upload keeps its old frame") |
| `test_forge_gt_race_view.py::test_wheels_turn_and_brake_lamps_light_in_the_cars_palettes` | changed | as before, over 30 s, not 20 (18 braking car-frames in the first 20 on this build: under its "the check saw something" floor of 20) | |

## 8. What I could not do, and for the next audit

- Of audit-1's two green plants, `merge_noclear` is now red (the start
  test's strip-clear check); **`sep_narrow` is still green** (§2 A1-3: the
  narrowed width is covered by the new converging-line rule in `fgtl_seek`,
  and no merge or pass in the tested scenarios began with a rival 6–13
  texels from its target strip). `no_conv` (`FGT_LN_CONV` 6 → 0) and
  `yield_kept` stay green: in the tested scenarios the level check alone
  keeps the converging cars apart, and the home check releases the cap in a
  few ticks — a test that fails without the converging-line rule needs a
  scenario built for it (two rivals placed level before a crossing of their
  lines), not made here. The rollout's whole kernel put back
  (`kernel_reverted`) fails the pass test and the no-crawl test.
- Passing between rivals of the designed pace gaps does not happen (§2
  A1-4): that is the fields', not the kernel's — the owner's call.
- Feel: nobody has watched a rival drop behind a level car where the lines
  meet, nor a pass begin or not begin, by hand.
- `make gates` (the kit's whole suite) not run.

