# SUPERFORGE GT — round 4, the race side: remediation-1

Remediation of `docs/audit/forge_gt-round4-race-audit-1.md` (audit-1 of
`claude/fgt-round4-race` at `6d8e544e`), on the owner's binding decisions,
together with the rival-AI audit-2 the orchestrator added mid-way
(`docs/audit/forge_gt-lines-audit-2.md`, PARTIAL: A2-1 … A2-7 and "pass
each other when needed"). Branch `claude/fgt-round4-race2`: the race
features (`bc48d6b0`) merged with the rival-AI remediation
(`claude/fgt-baked-lines`, `e1f0b066`) so that everything here is designed
and measured on the final rival code.

Every number below was measured on the cycle-accurate emulator (Mesen2,
the lockstep core) from a frozen copy of the build named with it, each
process with its own `SF_MESEN_HOME`, never more than two emulator
processes at once. Scratch tools are named `<scratch>/…` and are not
committed; the commands that matter are the committed tools'.

Builds:

| name | what | ROM md5 |
|---|---|---|
| m0 | the merge, nothing else | `66daa91690315b5b0466073f8158760b` |
| r0..r3 | m0 + the new sound effect, four boost sizes (§2.3) | `388fe861…`, `8547e98a…`, `0c96ad92…`, `33b41be7…` |
| f1 | r2's boost + the NEON HARBOR fields (§2.1), the rival kernel still the merge's | `109bf951f6bb3ba5348318622b373d0d` |
| k1..k5 | the rival-kernel fixes in turn (§3) | k5 `89120d2ba777e4874f6c7b1b9ab33125` |
| fin0 | k5 = the tree with the HARD fields (§2.4) — every verifying race, scan and start check | `89120d2ba777e4874f6c7b1b9ab33125` |
| final | the committed tree: fin0 (the later edits are comments and docs) | `89120d2ba777e4874f6c7b1b9ab33125` |

## 1. The merge

`git merge --no-ff claude/fgt-baked-lines` into a branch from
`claude/fgt-round4-race`: one textual conflict, `docs/fgt/design.md`'s test
table (both rows kept: the lines module as remediated, the round-4 module).
`fgt_lines.asm` and `field_sweep.py` merged textually. Commit `a349eb67`,
ROM m0.

**`fgtl_arm` / `fgtr_slot` scratch** (audit-1 §6 risk a), read:
`fgtr_slot` (`fgt_race.asm` :363–388) writes only `RC_D0` (the player's
slot); `fgtl_arm` (`fgt_lines.asm` :389–431) calls it, then keeps
`slot * 8` in `RC_D1` only until the `adc` three instructions on; nothing in
the remediated file reads `RC_D0` or `RC_D1` across that call
(`fgtl_station`, called next, takes X only; the other `RC_D1` users are
`fgtl_tick`'s, set before use every tick). No change needed.

**The player anywhere on the grid** (risk b). The remediation's start
maneuver, `fgtl_form` and the lanes read a rival's pace order from its car
index (5 the quickest) and "further up the grid" from the index too;
`fgtr_slot` keeps the rivals in pace order round the player's slot, so the
order the code assumes still holds whatever slot the player has. Measured
(`<scratch>/start_check.py` on fin0, 30 s from the green, the sweep's
driver; contact from the kernel's own hold, `lines_watch.kernel_contacts`):

| event (circuit) | grid place | rocket | level | rival-rival contact ticks | rival ticks off the tarmac | rivals put back | player rescued | every rival on its own line by (ticks) | rival ticks touching the player |
|---|---|---|---|---|---|---|---|---|---|
| ROOKIE CUP 1 (SUNSET BAY) | pole | — | NORMAL | 0 | 0 | 0 | 0 | 334 | 0 |
| ROOKIE CUP 3 (SAKURA RING) | pole | yes | NORMAL | 0 | 0 | 0 | 0 | 330 | 4 |
| STREET CUP 1 (NEON HARBOR) | pole | yes | NORMAL | 0 | 0 | 0 | 0 | 280 | 1 |
| STREET CUP 1 | 2nd's slot | yes | HARD | 0 | 0 | 0 | 0 | 250 | 21 |
| STREET CUP 1 | 3rd's | — | NORMAL | 0 | 0 | 0 | 0 | 271 | 29 |
| STREET CUP 3 (GRAND CIRCUIT) | pole | — | NORMAL | 0 | 0 | 0 | 0 | 275 | 0 |
| STREET CUP 3 | 3rd's | yes | NORMAL | 0 | 0 | 0 | 0 | 263 | 1 |
| ROOKIE CUP 2 (PINE RIDGE) | 3rd's | yes | NORMAL | 0 | 0 | 0 | 0 | 295 | 0 |
| STREET CUP 2 (RED MESA) | 4th's | yes | HARD | 0 | 0 | 0 | 0 | 401 | 38 |
| WORLD GP 1 (RED MESA) | 4th's | — | NORMAL | 0 | 0 | 0 | 0 | 215 | 1 |

No rival touches another, leaves the tarmac or is put back; every rival
takes its own line in 3–7 s and is round its lap at 30 s. The rivals do not
steer round the player (they never did): from mid-grid the slower cars
behind it touch it at the start for up to 38 ticks when it is slower off the
line than they are. The round-4 pole test now runs six of these starts
(pole and mid-grid, with and without a rocket start) and reads the
kernel's contact hold (§5).

## 2. The owner's decisions

### 2.1 NEON HARBOR: no car a new career brings with one or two parts wins

**What a new career can have by then.** 12,000 CR, and a car is needed to
race: the PICO 13 (6,500) or the SPARRA RS (9,800), sold back for 60 %.
Events can be replayed for their prize money, so in money alone every car
is reachable; the line I drew is the game's own: the cars of the event's
class or a lower one. STREET CUP 1's own car is the HALCYON C (class B), so
its set is the PICO 13, SPARRA RS, HALCYON C, BISON V8 and GLACIER X4;
PRO TROPHY 3's is the NOVALUX S (class A), so it adds the MERIDIAN GT and
the NOVALUX S. In replays (`<scratch>/reach.py`: the cheapest starter,
every earlier event won once, then the best-paying one replayed; parts not
counted):

| car | class | price | STREET CUP 1: replays of ROOKIE CUP 3 (2,400) | PRO TROPHY 3: replays of PRO TROPHY 2 (11,000) |
|---|---|---|---|---|
| SPARRA RS | C | 9,800 | 0 | 0 |
| HALCYON C | B | 18,500 | 2 | 0 |
| BISON V8 | B | 24,000 | 4 | 0 |
| GLACIER X4 | B | 29,500 | 6 | 0 |
| MERIDIAN GT | A | 46,000 | 13 (outside: "a better car") | 0 |
| NOVALUX S | A | 88,000 | 31 | 4 |
| AEGIR LM | S | 250,000 | 98 | 19 (outside) |

**Their best one or two parts, and the drivers.** "Best" by what they do,
whatever they cost (with replays any part is affordable). On NEON HARBOR
power wins: in the HALCYON C with the late-braking driver (solo laps, the
race cut to two laps — the standing lap and one flying, `<scratch>/solo2.py`
over `field_sweep.py --solo`):

| HALCYON C + | late | flat out (`--driver flat`) |
|---|---|---|
| nothing | 71.78 | 80.42 |
| TURBO KIT + WIDE WHEELS (audit-1's winner) | 67.45 | 75.27 |
| INTERCOOLER + RACE CAMS | **65.25** | 72.15 |
| INTERCOOLER + RACE COMPOUND | 65.40 | 73.60 |
| INTERCOOLER + LIGHT FLYWHEEL | 65.65 | 72.23 |
| LIGHT FLYWHEEL + RACE COMPOUND | 66.73 | 74.40 |

The scripted flat-out driver (`field_sweep.py --driver flat`, added: the
throttle always, the sweep's steering and passing) is 7–9 s a lap slower
than braking in every car: it hits the walls square where a player rides
them, so it is no proxy for the owner's driving (§2.2 and the paper cuts).
The bracket's quickest on this circuit is the late-braking driver (`late`)
in every car measured; the other cars with the three strongest pairs
(late; a lap alone is the circuit's, not the event's: the same car and
parts measured identically on both NEON HARBOR events, so the laps file
carries them under both):

| car + best two parts (late) | lap | quicker than its stock lap |
|---|---|---|
| PICO 13 + INTERCOOLER + LIGHT FLYWHEEL | 71.98 | — |
| SPARRA RS + INTERCOOLER + LIGHT FLYWHEEL | 69.22 | — |
| HALCYON C + INTERCOOLER + RACE CAMS | 65.25 | 9.1 % |
| BISON V8 + INTERCOOLER + RACE COMPOUND | 63.20 | — |
| **GLACIER X4 + INTERCOOLER + RACE CAMS** | **62.57** | — (STREET CUP 1's quickest) |
| MERIDIAN GT + INTERCOOLER + LIGHT FLYWHEEL | 59.32 | — |
| **NOVALUX S + INTERCOOLER + RACE COMPOUND** (or + RACE CAMS) | **56.52** | 6.4 % on its 60.37 (PRO TROPHY 3's quickest) |

**The fields** (`field_design.py --design`, the all-out rule unchanged in
form: the leader the slowest candidate at least `ALLOUT_LEAD` (1 %) a lap
quicker than the quickest lap measured there — now every reachable car's
best and the stock car's every driver, `event_info` `reach` / `stock_best`).
No rival of the catalogue at tune 0..3 laps NEON HARBOR quicker than 59.70
(an AEGIR LM t3 ACE), so PRO TROPHY 3 could not be designed: seven all-out
drivers were added who take the line's corners quicker than ACE (SURGE
1.06, BLITZ 1.08, FURY 1.10, RAZOR 1.12, STORM 1.14, DEMON 1.17, MANIAC 1.20,
all at 100 % of the top speed; `gen_game_data.py DRIVERS` 24–30, used only
on an all-out circuit, `ALL_OUT_DRIVERS`). Cars 1..4 are designed as before
(10.5, 8, 5.5, 3 % slower than the stock car's sweep driver, 106 % top
speed allowed).

| | before (round 4) | after |
|---|---|---|
| STREET CUP 1, back → pole | HALCYON t1 ACE, GLACIER t1 FLATOUT, GLACIER ACE, SPARRA t3 PUSH, BISON t3 FULL | SPARRA t2 SURGE, HALCYON t1 BLITZ, HALCYON STORM, GLACIER SURGE, **AEGIR LM RAZOR** |
| its laps alone (lines_model) | 81.32 … 71.02 | 81.27, 79.67, 77.63, 75.83, **61.87** (1.1 % under 62.57) |
| PRO TROPHY 3, back → pole | MERIDIAN t3 FLATOUT, AEGIR FULL, AEGIR PUSH, AEGIR ACE, AEGIR t3 ACE | MERIDIAN t3 ACE, NOVALUX t1 FURY, NOVALUX STORM, MERIDIAN t1 MANIAC, **AEGIR LM t3 DEMON** |
| its laps alone | 70.32 … 59.70 | 68.90, 67.30, 65.73, 63.97, **55.40** (2.0 % under 56.52) |

**Whole races on fin0** (`field_sweep.py E --laps --driver D --car M --parts P
[--last 2] --frozen fin0`; "leader +x" = the pole car x s ahead at the
player's flag):

| STREET CUP 1 | place | leader |
|---|---|---|
| **GLACIER X4 + INTERCOOLER + RACE CAMS, late (the quickest a new career brings)** | **2nd** | +3.93 s |
| the same from the front row (`--last 2`) | 2nd | +2.28 s |
| BISON V8 + INTERCOOLER + RACE COMPOUND, late | 2nd | +5.87 s |
| HALCYON C + INTERCOOLER + RACE CAMS, late | 2nd | +11.95 s |
| HALCYON C + TURBO KIT + WIDE WHEELS, late (won it at audit-1) | 2nd | +18.10 s |
| SPARRA RS + INTERCOOLER + LIGHT FLYWHEEL, late | 2nd | +24.47 s |
| stock HALCYON C: sweep / late / pack | 2nd / 2nd / 2nd | +36.82 / +31.27 / +38.28 s |
| better: GLACIER X4 + four parts (IC, CAMS, FLYWHEEL, COMPOUND), late | **1st** by 5.28 s | — |
| better: MERIDIAN GT + INTERCOOLER + LIGHT FLYWHEEL, late | **1st** by 4.88 s | — |
| HALCYON C + the same four parts, late | 2nd | +0.17 s |

| PRO TROPHY 3 | place | leader |
|---|---|---|
| **NOVALUX S + INTERCOOLER + RACE COMPOUND, late (the quickest)** | **2nd** | +5.48 s |
| the same from the front row | 2nd | +4.62 s |
| NOVALUX S + INTERCOOLER + RACE CAMS, late | 2nd | +5.67 s |
| MERIDIAN GT + INTERCOOLER + LIGHT FLYWHEEL, late | 2nd | +16.67 s |
| stock NOVALUX S: sweep / late | 2nd / 2nd | +28.97 / +21.55 s |
| better: NOVALUX S + four parts, late | **1st** by 5.03 s | — |
| better: AEGIR LM + INTERCOOLER + LIGHT FLYWHEEL, late | **1st** by 4.28 s | — |
| AEGIR LM stock, late (the next class's car, no parts) | 2nd | +7.73 s |

So nothing a new career brings with one or two parts wins either NEON
HARBOR event, from the back or the front row; a car with four parts, or the
next class's car with two, does. The stock car is still second (its pace
was not what made it easy), but the leader is now 21.5–37 s up the road from
it: on this circuit the leader is a runaway for anyone who has not
invested — the owner's rule, stated plainly. The HARD fields of the two
events were redesigned on the same laps (§2.4).

**The cause of "half a lap ahead".** The owner played v0.3 (ROM `78e5c826`,
the audited v0.3 base, before the baked lines). Its STREET CUP 1, raced on
that ROM with its own tools (`<scratch>/histrace.py` over the v0.3
`field_sweep.py`):

| v0.3, STREET CUP 1 | place | laps | the field's laps |
|---|---|---|---|
| HALCYON C stock, the sweep's careful driver | 2nd | 73.67, 73.68 | cars 1–4: 80.13, 78.60, 78.33, 77.30; pole 73.22–73.55 |
| **HALCYON C + TURBO KIT + WIDE WHEELS, the same driver** | **1st, by more than the run home** | **69.35, 69.40** | the same; pole 72.60 |

Two parts (7,900 CR) made the class car 4.4 % a lap quicker than the pole
car and 10–13 % quicker than the other four; over three laps the four were
24–33 s behind — a third to a half of a lap. Every rival ran exactly its
designed pace (its laps equal the v0.3 design record's parked laps:
80.13, 78.60, 78.30, 77.27, 72.60), none was put back or stopped (no step
over 24 texels, no rival under a texel a tick after the start), and with
the player ahead the catch-up eased nobody. So it was not a programming
error: it was the field's design — four of five rivals 4.5–11 % slower
than the STOCK car by design, the pole car 1.5 % quicker than the stock car
with a careful driver — against parts that give ~4–9 % for two purchases.
One thing besides the field let the owner drive it "flat out": NEON
HARBOR's walls slide a glancing car on at a sixteenth of its speed a tick,
which costs about what braking does (round 4's Dog-Leg measurements), so
not braking loses little there. That is the physics, which the owner kept.

### 2.2 The Dog-Leg (A1-1) — no change, the claim scoped

As built (the owner). The record's claim is now scoped where it is made
(`design.md` §1.2, `test_the_dog_leg_cannot_be_taken_flat_out`'s
docstring): flat out through the Dog-Leg is slower than braking in STREET
CUP 1's car; in a NOVALUX S, a MERIDIAN GT or a fully upgraded HALCYON C,
riding the walls is still quicker (audit-1's numbers).

### 2.3 The rocket start: obvious

**Size.** Measured against the grid neighbours in real starts
(`<scratch>/rocket_gap.py`: the event's field, the player's slot set, the
sweep's steering with the throttle held; progress along the grid's heading;
plain = B from the green's tick): four sizes built (r0..r3).

From mid-grid (the slot for 3rd), the player's lead over the car beside and
a row ahead (rival 4, slot 2nd) at 0.5 / 1 / 1.5 / 2 s, and the rocket's
gain over a plain start at 1 / 2 s:

| circuit | plain | 0.010 × 30 ticks (round 4) | **0.020 × 45 ticks (chosen)** | gain at 1 s / 2 s: round 4 → chosen |
|---|---|---|---|---|
| SUNSET BAY | −15, −8, −2, +4 | −10, +5, +19, +32 | −6, **+25**, +43, +61 | +13 / +28 → **+33 / +57** |
| NEON HARBOR | −15, −12, −12, −16 | −10, +2, +9, +12 | −6, **+21**, +44, +59 | +14 / +28 → **+33 / +75** |
| RED MESA | −13, −3, +7, +15 | −8, +12, +31, +46 | −3, **+31**, +55, +74 | +15 / +31 → **+34 / +59** |

From pole on NEON HARBOR the quickest rival passes a plain start in 1.3 s
(+18, +9, −8, −32 texels); with the boost it is held off (+27, +42, +48,
+43). From the back the car two rows ahead in the column is in the way; the
gain stops at its tail (+15 to +18 texels). I chose 0.020 texel a tick²
for 45 ticks (`FGT_BOOST_ACC` 1311, `FGT_BOOST_TICKS` 45: about twice a
HALCYON C's own pull for three quarters of a second, 54 km/h more at its
end): the smallest of the sizes tried that clears the car beside within the
first second on all three circuits by more than a car's length (18 texels);
0.016 × 45 cleared it by 15–26, and 0.025 × 40 adds 3–6 texels more. The
window and the no-cheese rules are unchanged; the boost is a race-tick
count, so PAL and NTSC stay tick for tick identical (the round-4 rocket
test, both consoles).

**The cue (A1-2).** `rocket_squeal`, a new sound effect: `tyre_squeal`'s
sound, longer (0.38 s), NORMAL priority and uninterruptible, first of the
normal class (`assets/fgt_audio/sound-effects.txt`, `fgt.terrificaudio`;
`fgt_snd.asm` queues it on `EV_BOOST`). The low-priority `tyre_squeal` was
dropped while `count_go` and the engine held both effect channels; a
normal-priority effect takes the engine's interruptible grain at once, so
the squeal starts on the boost's first frame; the engine note drops out for
its 0.38 s and returns on its next grain [corrected in remediation-2: the
engine note is gone ~0.45 s, the squeal plus a two-frame effect after it —
audit-2 N9] — nothing important loses a
channel (`count_go` keeps the other). Re-exported with a tad-compiler that
reproduces the committed export byte for byte before the change. The
rocket test now reads the S-DSP: an effect voice starts the squeal's
first pitch on the cue's frame or the next and holds it a fifth of a second
or more, on both consoles, and no plain start sounds it. No on-screen
indicator (the owner).

### 2.4 HARD: "will definitely try your patience"

**What 12,000 CR buys.** The PICO 13 with up to 5,500 CR of parts, or the
SPARRA RS with up to 2,200. The frontier measured (solo laps on HARD, the
bracket's two best drivers on each event):

| buy (CR) | ROOKIE CUP 1 | ROOKIE CUP 2 | ROOKIE CUP 3 |
|---|---|---|---|
| **PICO 13 + CLOSE RATIOS + SPORT EXHAUST (11,400)** | **48.47** (late3) | 66.67 (brake) | **42.25** (late) |
| SPARRA RS + SPORT EXHAUST + LIGHT SEATS (11,700) | 49.03 | **66.52** (sweep) | 43.85 |
| PICO 13 + ECU + MANIFOLD + EXHAUST + SEATS (11,900) | 49.57 | 66.95 | 43.88 |
| SPARRA RS + WIDE WHEELS (11,300; won it at audit-1) | 50.83 | 66.88 | 46.23 |
| PICO 13 + ECU + EXHAUST + SEATS + WIDE (10,800) | 51.13 | 68.12 | 46.27 |
| SPARRA RS + SPORT SPRINGS / ECU + SEATS | 51.17 / 51.23 | 68.03 / 68.30 | 46.35 / 46.22 |
| (the stock car, its best driver) | 54.35 | 71.43 | 46.42 |

**The fields.** `design_hard` now aims the pole car `HARD_LEAD` (2.5 %)
under the quickest of all of these too (`purse_*` laps in the laps file,
events 0–2); cars 1..4 as before. ROOKIE CUP 1's pole: a SPARRA RS t2 ACE,
47.27 (it was a SPARRA RS t0 HOTSHOT, 2.5 % under the stock car); ROOKIE CUP
2's: a GLACIER X4 SMOOTH, 64.90; ROOKIE CUP 3's: a SPARRA RS t3 ACE, 41.10.

**Whole races on HARD (fin0)** (`field_sweep.py E --laps --hard --driver D
--car M --parts P`; "leader +x": the pole car x s ahead at the player's flag):

| HARD | car + parts (driver) | place | leader |
|---|---|---|---|
| ROOKIE CUP 1 | **PICO 13 + CLOSE RATIOS + SPORT EXHAUST** (late3 / late / brake) | **2nd / 2nd / 2nd** | +4.58 / +5.20 / +5.65 s |
| | SPARRA RS + SPORT EXHAUST + LIGHT SEATS (late3) | 2nd | +5.02 s |
| | SPARRA RS + WIDE WHEELS (late3; won it at audit-1 by 2.2–3.4 s) | 2nd | +8.37 s |
| | stock PICO 13 (sweep / late3) | 4th / 4th | +15.28 / +14.55 s |
| ROOKIE CUP 2 | SPARRA RS + SPORT EXHAUST + LIGHT SEATS (sweep / brake) | 2nd / 3rd | +5.15 / +12.87 s |
| | PICO 13 + CLOSE RATIOS + SPORT EXHAUST (brake) | 2nd | +5.95 s |
| | SPARRA RS + WIDE WHEELS (brake) | 2nd | +6.88 s |
| | stock (brake) | 4th | +14.70 s |
| ROOKIE CUP 3 | PICO 13 + CLOSE RATIOS + SPORT EXHAUST (late / late3) | 2nd / 2nd | +6.92 / +7.42 s |
| | SPARRA RS + SPORT EXHAUST + LIGHT SEATS (late) | 2nd | +9.20 s |
| | stock (late) | 4th | +17.58 s |
| after a few podiums | SPARRA RS + SPORT ECU, EXHAUST, MANIFOLD, WIDE WHEELS, LIGHT SEATS (+6,900 CR), ROOKIE CUP 1, late3 | 2nd | +0.42 s |
| | **SPARRA RS + SPORT ECU, EXHAUST, MANIFOLD, CLOSE RATIOS, WIDE WHEELS (+9,900 CR)**: ROOKIE CUP 1 late3 / ROOKIE CUP 2 brake / ROOKIE CUP 3 late | **1st / 1st / 1st** | by 3.80 s / 5.08 s / more than the run home |
| STREET CUP 1 | GLACIER X4 + INTERCOOLER + RACE CAMS (late) | 2nd | +6.32 s |
| | GLACIER X4 + four parts / MERIDIAN GT + INTERCOOLER + LIGHT FLYWHEEL (late) | 1st / 1st | by 3.72 / 2.25 s |
| PRO TROPHY 3 | NOVALUX S + INTERCOOLER + RACE COMPOUND (late) | 2nd | +7.58 s |
| | AEGIR LM + INTERCOOLER + LIGHT FLYWHEEL (late) / NOVALUX S + four parts | 1st / 1st | by 2.85 / 3.55 s |

So a new HARD career's 12,000 CR, spent any way measured, wins none of the
first three events with any bracket driver, and is on the podium in all of
them (a second place pays 900, 600 for third); the SPARRA RS with CLOSE
RATIOS and four cheap parts — 9,900 CR more, about eleven second places —
wins all three. The patience is real: the stock car is 4th, 15–18 s down.
The later HARD events were not re-swept here: their fields are unchanged
but for NEON HARBOR's, and their winnability was shown by round 4 (the
class car with six cheap parts wins ten of twelve) on the kernel before the
rival remediation — not repeated (§8).

**NORMAL is untouched by this** (HARD fields are HARD's only; §4).

## 3. The rival kernel: the baked-lines audit-2

Brought in alone (`c768976c`): `docs/audit/forge_gt-lines-audit-2.md` and
its paper cuts, from `claude/fgt-baked-lines`. Tests first: the auditor's
constructions are now `tests/fgt_lines_cases.py` (one case a process,
`FGTCASE` json), run by four new lines tests; each was run on the merged
kernel (f1, "before") and on the fixed one (k5 / fin0, "after").

| finding | what changed (`engine/features/fgt_race/fgt_lines.asm`) |
|---|---|
| A2-1 (A1-1 untested) | no kernel change; `test_two_rivals_released_level_on_meeting_lines_do_not_grind` (the auditor's level-release construction, `level`) |
| A2-2 a contact blinds a rival | `fgtl_bump` keeps `CF_FOL` (it cleared it); a car held where a contact put it runs `fgtl_seek` on its turns through the hold (`fgtl_tick`, the hold branch) |
| A2-3 a give-way level with the passed car | `fgtl_inway` ignores a car whose pass names this one only while that pass is ACTIVE — a car giving way, dropped back or going home is in its way like any other; a give-way's cap is the passed car's speed less a texel a tick while that car is ahead of it, its PACE less a texel when level or behind (under its speed the two, each now seeing the other, would hold each other down); a give-way a station or more ahead of the passed car is done (`@yielding`) |
| "pass each other when needed" | a car quicker than the car in its way counts its turns held up (`CF_HELD`, a new car field: up a turn while quicker, down a turn in four with nobody in its way); held `FGT_LN_PATIENCE` (45 turns, 3 s) it asks to be let by: the pass may begin on a window long enough at its pace over the other car plus an eighth of that car's pace (`fgtl_reach` with the lift), `PS_PUSH` marks the pass, and the passed car lifts by an eighth of its pace while it lasts (`CF_LET`, a new field, renewed on each of the passer's turns, `FGT_LN_LET` 8 ticks); of the other lines the pass takes the one with the longest window whose strip is clear (it took the longest and gave up if that strip was taken) |
| A2-4 (LOW) | the furthest-push test judges the rejoin's slope over three ticks (≤ 0.16 a texel of run; 0.30 in one), not one tick at 0.25 |
| A2-5 (LOW) | the projection test checks the position of a car waiting for its upload too, by the held frame's anchor |
| A2-6 (LOW) | `rival_cost.py` counts car 5's part stamps only in a frame whose race tick wrote all of them (the A1-10 rule) |
| A2-7 (LOW) | `design.md` §8's passing sentence now says what was measured and what was not |

The car block grew by two fields (`forge_gt.inc` `CF_HELD`, `CF_LET`,
`FGT_CAR_FIELDS` 64; `state.toml` `cars` 384 words; `play.FIELDS`);
`fgtl_arm` clears both. All in A16/I16 (the candidate loop's four
pushes and pops are words both ways); `make width-check` 0 findings. Cost:
a hold's `fgtl_seek` on the car's turn while it is in a contact hold; the
lift a load and a branch a tick (a shift and a subtract while lifting); the
candidate loop's `fgtl_clear` per longer window, only when a quicker car
has a line to pass on.

**Before / after** (`tests/fgt_lines_cases.py`; contact from the kernel's
own hold):

| case | before (f1) | after (fin0) |
|---|---|---|
| `level 5` GRAND CIRCUIT, four level releases: pair contact ticks | 0, 0, 1, 0 | 0, 0, 1, 0 |
| `level 5` with A1-1's rule planted out (`a11_off`) | — | **0, 0, 25, 0** (the test's limit is 1) |
| `level 1` PINE RIDGE | 0, 0, 0, 0 | 0, 0, 0, 0 |
| `bump 5`: through the contact hold, CF_FOL | **0 every tick (blind)**; its speed rose to 23/256 texel a tick over the car ahead | names the car ahead from the hold's second tick; never over it by more than 8/256 |
| `swap 1 sweep 2` ROOKIE CUP 2, reversed pace, the sweep's driver racing: rival-rival contact ticks / longest give-way / longest crawl | **10** / 148 / 13 | 0 / 4 / 39 |
| `swap 11 parked 3` GRAND FINAL, reversed pace, the player parked: the order at the end / laps of the quickest car | 5, 4, 3, 1, 2 (no change past the pole car in three laps) / 65.70, 65.63 — **the train's**, alone it laps 63.13 | **1, 4, 3, 5, 2 — the pace order** / 63.38, 63.12, 63.13; car 4 (2 % quicker than car 5) by it in 24 s; no contact, no wheel off the road, longest give-way 4 ticks, longest crawl 84 |
| `swap 11 sweep 2` GRAND FINAL reversed, the sweep's driver racing (k4) | 0 contact; order 5, 4, 3, 1, 2 | 0 contact; order 1, 4, 5, 3, 2 |

The intermediate kernels found two regressions the committed tests could
not have shown: with every give-way capped under the passed car's PACE
(k1/k2), a give-way that could not drop back in a train held 42 s and
dragged three cars to 75 s laps; the cap by which car is ahead plus "a
station ahead: done" (k3) cured it. Holding the count of turns held up at
zero whenever the car ahead pulled four stations clear (k3/k4) kept a 2 %
quicker car behind for three laps; the slow run-down (k5) let it by in 24 s.

## 4. NORMAL, all twelve events

`field_sweep.py E --laps --frozen fin0` (the sweep's driver, the event's
stock class car, a fresh career: the back of the grid), against the same
races on the merge (m0) — m0 is line for line the rival-AI remediation's
own sweep (`20afac4b`, its `fs_a30_*` logs) on all ten events round 4 left
alone:

| event | merge (m0) | final (fin0) |
|---|---|---|
| ROOKIE CUP 1 | 2nd, 112.7 s, leader +0.53 s | 2nd, 113.0 s, leader +0.75 s |
| ROOKIE CUP 2 | 2nd, 147.8 s, +0.93 | 2nd, 148.1 s, +0.93 |
| ROOKIE CUP 3 | 2nd, 143.2 s, +0.32 | 2nd, 143.2 s, +0.33 |
| STREET CUP 1 (NEON HARBOR) | 2nd, round 4's field | 2nd, 224.2 s, **+36.82** (§2.1, by the owner's rule) |
| STREET CUP 2 | 2nd, 128.2 s, +0.92 | 2nd, 128.8 s, +1.18 |
| STREET CUP 3 | 2nd, 221.9 s, +1.12 | 2nd, 221.6 s, +0.87 |
| PRO TROPHY 1 | 2nd, 175.1 s, +1.33 | 2nd, 175.0 s, +1.33 |
| PRO TROPHY 2 | 2nd, 148.6 s, +0.93 | 2nd, 148.6 s, +0.92 |
| PRO TROPHY 3 (NEON HARBOR) | 2nd, round 4's field | 2nd, 252.3 s, **+28.97** (§2.1) |
| WORLD GP 1 | 2nd, 185.1 s, +0.87 | 2nd, 185.0 s, +0.78 |
| WORLD GP 2 | 2nd, 263.5 s, +0.73 | 2nd, 263.2 s, +0.73 |
| GRAND FINAL | 2nd, 363.5 s, +0.65 | 2nd, 363.5 s, +0.63 |

The stock car is SECOND on all twelve. On the ten events no field changed
the races are no longer line for line the merge's: the rival kernel's
changes of §3 move them by up to 0.6 s of race time and 0.26 s of the
leader's lead (the player's first lap differs by a few tenths: the start's
contacts are now followed through; the field, the paces and every rival's
flying laps are the same to a few hundredths). No field outside NEON
HARBOR was redesigned; the designer still reproduces every one
(`test_every_field_is_the_designers_own`).

## 5. Tests

New and changed tests, what each reads, and the fault plant that turns it
red (one change, in a copy of the tree, `<scratch>/plant.py`: the clean
md5 first, the plant, the named test, the file restored byte for byte and
touched, the clean md5 again):

| test | new / changed | reads | plant → result |
|---|---|---|---|
| `test_forge_gt_lines.py::test_two_rivals_released_level_on_meeting_lines_do_not_grind` (×2: GRAND CIRCUIT, PINE RIDGE) | new (A2-1) | the pair's contact ticks from every rival's CF_HIT (`kernel_contacts`) after a level release from the kernel's own rescue | `fgtl_inway`: `bne @lvl` → `bne @no` (the level rule off): **red** — `track 5, waypoint 42 lines [0, 2]: the pair touched on 25 ticks` |
| `…::test_a_rival_in_a_contact_hold_still_follows_the_car_ahead` | new (A2-2) | through the hold: CF_FOL and CF_SPD against the car ahead's; then CF_HIT contacts | the hold branch's `jsr fgtl_seek` → `nop`s: **red** — `rival 4 at station 140: blind through the hold (CF_FOL [0, 0, 0, 0, 0, 0, 0])` |
| `…::test_a_rival_held_up_by_a_slower_one_gets_by` | new (passing) | the order along the lap (CF_LAP/ST/SF) at the end of three laps of a reversed-pace grid, the quickest car's lap crossings against its lap alone (lines_model), CF_HIT contacts, the floor under every rival, CF_PASS's give-way, the crawl (CF_SPD against CF_TGTE and the cars ahead) | FGT_LN_PATIENCE 45 → 256 (the let-by never asked for): **red** — `rival 4 (alone 64.20 s) did not get by rival 5 (65.67 s): order [1, 5, 4, 3, 2]`. (Against the test's first form — only the quickest car checked — this plant and three narrower ones stayed green: the lift in the pass's window rule alone, the passed car's lift alone, and the clear-window choice of line: the quickest car, 4 % quicker, gets by on the give-way fixes of A2-3 alone; the 2 % car needs the let-by. The test was made to check every car 2 % quicker than one it started behind; that form passes on the final build, `1 passed in 236.97s`, run on its own after the module run below.) |
| `…::test_a_give_way_in_a_reversed_grid_neither_grinds_nor_crawls` | new (A2-3) | the same with the sweep's driver racing on ROOKIE CUP 2 | `fgtl_inway`: `bit #(PS_YIELD \| PS_BACK \| PS_HOME)` → `bit #0` (a give-way unseen again): **red** — `rivals touched: [[1220, 1, 2], [1221, 1, 2], …]`, 60 contact ticks |
| `…::test_a_rival_pushed_as_far_as_a_push_goes_rejoins_without_a_jump` | changed (A2-4) | CF_LAT over three ticks against the run | `fgtl_maneuver`: the size's `bpl :+` → `bra :+` (the rejoin overflow back): **red** — `event 5 car 1 side -1: offset -18.44 -> -45.57 in three ticks` |
| `test_forge_gt_race_view.py::test_rivals_are_drawn_where_the_camera_projects_them_and_at_the_right_size` | changed (A2-5) | a pending car's OAM box against the projection, by the held frame's anchor | not planted: no one-line fault moves only a car waiting for its upload (the projection of every other car would fail first); the branch is read, and it runs on the final build (26 passed) |
| `test_forge_gt_round4.py::test_the_rocket_start_is_a_press_between_the_last_beep_and_the_green` | changed (A1-2, size) | the player's speed tick for tick against the model with the new boost, both consoles; the S-DSP effect voices: the squeal's pitch from its source, its onset frame, how long it holds; none in a plain start | `fgt_snd.asm`: `SFX::rocket_squeal` → `SFX::tyre_squeal` (the old cue): **red** — `ntsc inside: no effect voice took up the squeal by the frame after the cue` |
| `…::test_a_nailed_start_pulls_away_from_the_cars_beside` (×2: SUNSET BAY, RED MESA) | new (the owner's "obvious") | every car's world position along the grid's heading, a plain and a rocket start from mid-grid | `FGT_BOOST_ACC` 1311 → 655: **red** — `the rocket start is +8 texels on rival 4 at one second` |
| `…::test_a_player_on_pole_or_mid_grid_does_not_break_the_start` (×6) | changed (the merge's risk b) | the badge's grid place; CF_HIT contacts between rivals; CF_SURF and the floor under every rival; steps of more than 24 texels; lines, laps, STUCK; the player's rescue events | `fgtr_slot`: the rivals' `inc a` past the player's slot → `nop`: **red** — `event 0: cars 0 and 5 share the grid at (1502, 619)` |
| `…::test_no_car_a_new_career_brings_wins_on_neon_harbor` (×2: events 3, 8) | new (the owner's rule) | US_RES_PLACE and the pole car's flag of a whole race, the quickest reachable car | STREET CUP 1's leader's driver RAZOR → ACE (an AEGIR LM ACE, 64.48): **red** — `event 3: the GLACIER X4 with parts (2, 4) won` |
| `…::test_hard_is_not_won_with_the_starting_purse_but_is_with_upgrades` | new (A1-4) | US_RES_PLACE of two whole HARD races | HARD ROOKIE CUP 1's pole car back to round 4's (SPARRA RS t0 HOTSHOT): **red** — `the starting purse's car finished 1` |
| `test_fgt_tools.py::test_the_leaders_beat_what_a_new_career_can_bring` | new | the catalogue's leaders' exact laps (lines_model) against every measured lap in the laps file; that the file holds a lap for every reachable car and both purse cars | the same leader plant as P10: **red** — `STREET CUP 1: the leader laps 64.48, the quickest a new career brings 62.57` |
| `test_fgt_tools.py::test_every_field_is_the_designers_own`, `…hard_field…` | unchanged, now over the new fields | the catalogue against `design` / `design_hard` | (the round-4 plants P8; the data changed, not the test) |
| `test_forge_gt_round4.py::test_the_dog_leg_cannot_be_taken_flat_out` | docstring only (A1-1's scope) | — | — |

## 6. Frame cost

`frame_scan.py E [--noline] [--hard] [--last N] [--rocket] --frozen fin0`
(the new options, A1-6), whole races green → flag → run home, every frame;
NTSC and PAL (`SF_REGION=pal`). Budget 95 %: 248.9 of 262, 296.4 of 312.

| event | driver | level | grid | rocket | NTSC worst to the flag / after (of 262) | PAL (of 312) | dropped |
|---|---|---|---|---|---|---|---|
| STREET CUP 1 (NEON HARBOR) | sweep | NORMAL | back | yes | 222 (84.7 %) / 147 | 269 (86.2 %) / 189 | 0 |
| STREET CUP 1 | pack | NORMAL | pole | yes | 193 / 155 | 256 / 192 | 0 |
| STREET CUP 1 | sweep | HARD | pole | — | 198 / 157 | 255 / 187 | 0 |
| STREET CUP 1 | pack | HARD | back | yes | 222 / 155 | 264 / 193 | 0 |
| ROOKIE CUP 3 (SAKURA RING) | sweep | NORMAL | back | yes | 224 (85.5 %) / 160 | 279 (89.4 %) / 199 | 0 |
| ROOKIE CUP 3 | pack | NORMAL | pole | yes | 187 / 165 | 232 / 196 | 0 |
| ROOKIE CUP 3 | sweep | HARD | pole | — | 206 / 164 | 242 / 193 | 0 |
| ROOKIE CUP 3 | pack | HARD | back | yes | 223 / 166 | 262 / 199 | 0 |
| WORLD GP 1 (RED MESA) | sweep | NORMAL | back | yes | 214 / 164 | 273 / 217 | 0 |
| WORLD GP 1 | pack | NORMAL | pole | yes | 177 / 165 | 225 / 206 | 0 |
| WORLD GP 1 | sweep | HARD | pole | — | 208 / 164 | 253 / 201 | 0 |
| WORLD GP 1 | pack | HARD | back | yes | 215 / 183 | 275 / 210 | 0 |
| ROOKIE CUP 3 | pack | NORMAL | back | — | **227 (86.6 %)** / 167 | **290 (92.9 %)** / 200 | 0 |
| ROOKIE CUP 3 | pack | NORMAL | back | yes | — | 267 / 210 | 0 |

(The last two: the race the rival-AI remediation found binding on PAL —
289 of 312 there, 290 here — run as it was, and with a rocket start.)

None over 95 %, none dropped. A pole start is cheaper (the pack is behind
the camera); the rocket start does not raise the dearest frame. The race
ticks' own new cost (§3: a hold's seek, the lift's test) is below what a
whole-race scan resolves.

## 7. Suites and gates

One pytest process a module, each its own `SF_MESEN_HOME`, two at a time,
on the committed tree's build `89120d2ba777e4874f6c7b1b9ab33125` (each
module's log records that md5 before and after it ran). pytest's last
line, verbatim:

| module | result |
|---|---|
| test_forge_gt_race_rules | `22 passed in 1222.86s (0:20:22)` |
| test_forge_gt_lines | `15 passed in 1709.75s (0:28:29)` |
| test_forge_gt_round4 | `29 passed in 1158.58s (0:19:18)` |
| test_forge_gt_race_view | `26 passed in 450.63s (0:07:30)` |
| test_forge_gt_tuning | `22 passed in 452.06s (0:07:32)` |
| test_forge_gt_region | `11 passed in 522.40s (0:08:42)` |
| test_forge_gt_frontend | `31 passed in 166.91s (0:02:46)` |
| test_forge_gt_audio | `7 passed in 163.53s (0:02:43)` |
| test_fgt_tools | `15 passed in 103.95s (0:01:43)` |
| test_fgt_cars_convert | `16 passed in 4.24s` |
| test_fgt_sky_convert | `30 passed in 4.00s` |
| test_fgt_ui_convert | `20 passed in 2.56s` |
| test_fgt_show_convert | `60 passed in 8.95s` |
| test_fgt_tracks | `44 passed in 21.17s` |
| **total** | **348 passed, 0 failed** (round 4's 332 and the rival remediation's two, merged: 334; +5 lines, +8 round 4, +1 tools) |

Gates, `make <gate>`, every one exit 0: `width-check` (`width_lint: 0
finding(s) across 288 file(s)`), `tick-check` (`0 NEW finding(s) across 922
file(s); 352 held by the baseline`), `time-check` (`0 NEW finding(s) across
344 file(s)`), `cleanroom` (`clean`; a first run caught a test named
a test name containing a retail title — renamed), `map-check` (`0 NEW finding(s) across 344
file(s); 1610 accessor call site(s)`), `register` (`register OK`),
`rail-registered` (`rail-registered OK: 43 rail(s)`). `make microzero racer`:
`008b19045c002c1026f87696e9350472`, `c6021c66b674d3a88c89db16f4708c26` —
unchanged. The build is deterministic: two fresh copies of the tree
(`git archive`) built `89120d2b…` too.

## 8. Owner questions closed, and what I could not do

**Audit-1's findings, closed:**

| id | what was done |
|---|---|
| A1-1 (HIGH) | the owner kept the Dog-Leg and the walls; the claim scoped in `design.md` §1.2 and the test's docstring (§2.2) |
| A1-2 (MEDIUM) | the cue moved to the boost's start (`rocket_squeal`), the boost made obvious, and the test reads the S-DSP (§2.3) |
| A1-3 (MEDIUM) | the owner's reading: every reachable car, the HALCYON C included; nothing a new career brings with two parts wins NEON HARBOR (§2.1) |
| A1-4 (MEDIUM) | HARD's first events beyond the starting purse; winnable after a few podiums (§2.4) |
| A1-5 (LOW) | re-scanned with rocket and pole starts: 227 / 290 of 262 / 312 (§6) |
| A1-6 (LOW) | `--last N` and `--rocket` on `field_sweep.py` and `frame_scan.py` |
| A1-7 (LOW) | `HANDOFF.md` §5: byte 53 the last place; 52 and 54..63 spare |
| A1-8 (LOW) | the window kept as the owner wants it (last beep to the green) |
| A1-9 (LOW) | out of scope (the chevrons), deferred |

**What I could not do, or did not:**

- No player's hands or ears: how the rocket's squeal and its 54 km/h feel,
  how a NEON HARBOR leader 21.5–37 s up the road from a stock car feels, how
  a HARD career of eleven second places feels, how the let-by looks (a car
  lifting by an eighth while another goes by) — all need the owner.
- The scripted flat-out driver is no proxy for the owner's driving (§2.1);
  a human who rides NEON HARBOR's walls well may be quicker than the
  late-braking script in the cars tested. The leader's margin over the
  quickest reachable car is 1 % a lap (2.3–5.9 s a race); a skilled
  wall-rider in a GLACIER X4 with two parts might find it.
- HARD after the first three events was not re-swept on the final kernel:
  the round-4 measurement (the class car with six cheap parts wins ten of
  twelve) predates the rival remediation. HARD's PAL/NTSC tick identity was
  not run on its own (HARD adds no frame-dependent code; the region suite
  and the rocket test cover the ticks).
- The rocket's gap numbers (§2.3) were measured on r0..r3 (the merged rival
  kernel); the final build's boost is r2's, and the committed test
  (`test_a_nailed_start_pulls_away_from_the_cars_beside`) holds its bounds
  on the final build. The A2-5 projection test change was not planted
  (§5): no one-line fault moves only a car waiting for its upload.
- The STREET CUP 3 slowed-pole race (audit-2 A2-7) was not re-measured
  under the let-by rule.
- `rival_cost.py`'s part windows (A2-6) are fixed by reading; the
  profiling build was not run to show the new numbers.
