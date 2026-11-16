# SUPERFORGE GT — design and engineering record

`game/forge_gt` · `make forge_gt` → `build/forge_gt.sfc` (4 MB LoROM, FastROM,
battery RAM) · features `engine/features/fgt_*` · tools `tools/fgt/` · art
`art/fgt/` · audio `assets/fgt_audio/` · tests `tests/test_forge_gt_*.py`,
`tests/test_fgt_*.py`.

A career racing game for the SNES, written in 65816 assembly on the
SuperForge kit. Buy a car, race six Mode 7 circuits against five rivals for
prize money, spend it on parts, and feel the parts in the car.

This file says what was built, why it is shaped the way it is, and what was
measured. The art contracts are in [`art_bible.md`](art_bible.md); the sound
design is in [`assets/fgt_audio/README.md`](../../assets/fgt_audio/README.md).

---

## 1. The game

| | |
|---|---|
| Cars | eight, from a 78 hp city car to a 560 hp prototype; each modelled and rendered in Blender — once for the race (33 angles × 7 sizes, from above) and once for the showroom (33 angles from the backdrop's own low camera) |
| Circuits | six, each a 4096 × 4096-texel world with its own tile set, palette, sky and racing line |
| Events | twelve — three cups of three, a two-race grand prix and a final; a podium opens the next |
| Parts | twenty-three, in nine kinds (engine, turbo, exhaust, gearbox, tyres, suspension, brakes, weight, aero), bought in any order from the car's class's list (eleven, nine, five or three) |
| Money | prize money by finishing place; a car sells back for 60 % of its price; three careers on battery RAM, each under its driver's initials |
| Rivals | five a race, chosen per event: a car (model, tune step, paint) and one of nine drivers, from an ace to a learner |
| Music | eleven original songs — title, menu, results, two stings and one for each circuit — and forty-three sound effects, twenty of them the engine voices and six the rivals' (Terrific Audio Driver, forked: `vendor/tad/README.md`) |

**Controls.** Race: B throttle, Y brake, A handbrake, d-pad steers, START
pauses, SELECT puts the car back on the racing line; with manual gears (an
option) R changes up and L down. Menus: d-pad, A / START accepts, B goes
back; in the garage Y sells the car shown, and on DRIVERS Y erases the career
shown (each asked twice).

**On screen in a race.** Place badge, lap, race time, speed in large digits
(km/h or mph: an option), a rev bar that follows the gears with the gear's
number at its end, the circuit's minimap with a dot per car,
start lights, banners (FINAL LAP, FINISH, PAUSE, WRONG WAY), and a **corner
arrow** read off the racing line ahead — which way the road turns and how
hard, in three strengths. Wheels turn and brake lamps light (palette
animation, per car); tyres smoke in a slide and off the line; dust on grass;
sparks on contact.

**The loop.** Title → DRIVERS (one of the battery's three careers, or a new
one under three initials) → HOME (race, garage, dealer, tune shop, options,
save) → an event
→ lights, laps, flag → results (place, prize, time, unlock) → the money goes
to the dealer or the tune shop → the next event.

**The title** (round 4) is the key art with three sprite effects on it — a
light sweeping the logo, glints on the car's headlights and paint, a warm
glow running round PRESS START (§3, "The title's effects") — and it takes a
code, entered on the pad, that starts a DEBUG session for that power-on:
every career chosen has every event unlocked and 5,000,000 CR to buy any car
with, and nothing is written to the battery (§3, "The code").

### 1.1 What a part does

A car is five **stat levels**, 0..15 each: ACC, TOP, GRIP, BRK, HND. The
levels select rows of generated tables (`tools/fgt/gen_game_data.py`); the
kernel computes no handling number at run time:

| stat | table | what the driver feels |
|---|---|---|
| ACC, TOP | `ACCTOP[acc][top][speed band]` | the acceleration curve, and where it runs out |
| TOP | `VMAX[top]` | top speed (3.0 + 0.215 × level texels a tick; × 60 = km/h on the HUD) |
| GRIP | `GRIP[grip][band]` | how fast the *direction of travel* may turn: lateral grip ÷ speed |
| BRK | `BRAKE[brk]` | deceleration |
| HND | `STEER[hnd][band]` | how fast the *nose* turns |

The gap between the last two is the handling model. The nose turns at the
HND rate; the direction of travel follows at the GRIP rate; the angle the
nose leads by is **slip**. On the road, on the pedals alone, slip is held to
4° and costs nothing: a held d-pad is an arc at the tyres' limit, and a bend
tighter than the car's GRIP row allows is taken wide — understeer is the
whole penalty, and the reason tyres matter more than power on a twisty
circuit. (The first build let a held d-pad open the slip to 28° and scrubbed
speed for every degree: above about 100 km/h holding left or right was a
slide that cost ten times what the engine could give back. The owner's
play-test called it punishing; it was.) The **handbrake** is the one way to
ask for a slide: while A is held the tyres let go — slip to 28°, scrubbing
speed, squealing and smoking past 4° — the nose comes round half as fast
again and the car drags at half its brakes' rate; let go, the slide closes
at 1.5° a tick. Grass and sand are always loose; they halve grip and
acceleration and hold the car to a speed cap (2.2 and 1.4 texels a tick:
132 and 84 km/h — run wide and the pack is still in sight). Barriers stop a
head-on hit and slide a glancing one.

**Rescue.** Barriers can make a pocket no steering gets out of (the inside
of a right-angle corner). The player's car on the throttle (and not the
brake) and going nowhere for a second and a half is put back on the racing
line, at rest, facing along the circuit. (A rival follows a baked line and
is never stuck; the rule is kept for it as a backstop, one tick in four,
and puts it back on its own line at that waypoint's station: §1.2.) "Going nowhere" is a
speed under a quarter texel a tick, or a tick that ends on the texel it began
on (a car square against a flat barrier keeps a speed and does not move).
The count leaks rather than clears: a tick that does move the car takes
eight off it, because a car held square against a flat barrier still creeps
a texel along it about once a second, and that is not going anywhere.
SELECT does the same at once. The car goes to the last waypoint it reached
*that is not ahead of it* — the kernel steps back along the line, up to six
waypoints, until the car is at or past the one it picks — so a rescue can
only lose ground, on the start grid as anywhere else
(`test_select_puts_the_car_back_on_the_line_and_never_gains_ground`). The
all-events sweep found the need: before it, cars pinned themselves for ever
on the walled city circuit.

**Losing the line.** Laps are counted along the racing line: a waypoint is
passed by coming within 40 texels of it. A car that cuts further than that
(or takes GRAND CIRCUIT's pit lane) used to stop counting, silently. Now a
car that has been moving for two seconds without reaching a waypoint looks
much further along the line and much wider (24 waypoints, 96 texels) and
picks the race up where it rejoins; ten seconds without one and it is
rescued. A skipped stretch is not a short cut that pays: the lap still needs
the line's end.

A part is a delta on the five levels (plus horsepower and kilograms for
the readout; since tuning phase 1's remediation no part takes a level away). Fitting WIDE WHEELS moves the car two GRIP rows up — and
the tune shop shows that as green segments on the stat bar before the money
is spent. No part needs another first: a car's parts can be bought in any
order and parts of one kind add up — so a career can spend on acceleration
and top speed alone, or on tyres alone.

**Parts by class, and ceilings** (tuning phase 1 and its remediation). The
owner: *"we could theoretically take the first car, keep throwing upgrades
at it, and it could perform better than the best car … there should be a
cap on upgrades you can slap in before you have to go to the next class of
car. … Some performance overlap between upgraded lower tier cars and the
base version of the next tier, but you shouldn't be able to max out all the
bars with the first car. … there's no way to turn your Honda Civic into a
Ferrari."* And: *"The next class of car in real life comes with some race
parts already, like a turbo, ecu, etc., so, for that class, the cheap parts
don't apply."* Before phase 1 every part fitted every car and only 15
bounded a level: a PICO 13 with all twenty parts out-stated a stock AEGIR
LM. Phase 1's first ceilings sat far below what a list added (two thirds of
a class-C list could never raise a level) and its overlap was designed on
stat totals, which did not hold on the road (audit-1 A1-1, A1-2). Now:

- **Tiers and lists** (`gen_game_data.py` PARTS' last field, `TIERS`): a
  class's list starts where its stock car's spec ends. STREET 900–1,800 CR
  (SPORT ECU, SPORT EXHAUST, LIGHT SEATS, SPORT PADS, WIDE WHEELS, SPORT
  SPRINGS) and SPORT 2,600–6,400 CR (RACE MANIFOLD, PORT + POLISH, CLOSE
  RATIOS, SPORT TYRES, TURBO KIT) are **class C's** list (11); CHASSIS
  3,600–5,600 CR (AERO KIT, CARBON PANELS, BIG DISCS, RACE DAMPERS) and RACE
  8,500–14,500 CR (RACE CAMS, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL,
  INTERCOOLER) are **class B's** (9); RACE alone is **class A's** (5); and
  **class S** has three WORKS parts of its own, 18,000–26,000 CR (QUALI MAP,
  VENTURI FLOOR, CARBON BRAKES: small gains). A car's factory spec is its
  STOCK LEVELS and nothing else — a B car's levels already are what the
  sport tier gives, an S car's what the race tier gives; no part is ever
  marked as fitted on a new car (no bit in a new car's mask, no catalogue
  record). Stats = stock + the parts the player bought, held at the
  ceilings. No part takes a level away (phase 1's AERO KIT cost TOP and made
  a capped car slower). The ROM carries the fit in each part record's byte
  6, a bit per class (`fgt_part_tab`), the class index in each car record's
  byte 7 (`fgt_car_tab`).
- **The ceilings** (`ceilings`, `CEILING_TRIM`; `fgt_car_ceil`, whose pad
  bytes are 0): stock + everything the car's list adds, less a TRIM of a
  level or two of TOP or GRIP on a class's better cars (SPARRA RS TOP 1 GRIP
  1, BISON V8 TOP 2, GLACIER X4 GRIP 2, NOVALUX S TOP 2). A trim never falls
  inside a part's whole line — every part on a trimmed car's list also
  carries a level of a stat the trim does not touch, or more of the trimmed
  stat than the trim (asserted by the generator) — so **every part on a
  list raises a level from any state, in any order, and the ceilings are
  reached only with the whole list on** (`tests/test_fgt_tools.py` checks
  every subset). On an untrimmed car every part adds its whole line, always.

| car | class | stock | maxed within its list = ceiling | list |
|---|---|---|---|---|
| PICO 13 | C | 2/1/3/3/5 | 7/5/5/6/10 | 11 parts |
| SPARRA RS | C | 3/2/4/4/7 | 8/5/5/7/12 (trim TOP 1, GRP 1) | 11 |
| HALCYON C | B | 4/4/5/5/6 | 8/8/9/9/11 | 9 |
| BISON V8 | B | 6/6/4/4/3 | 10/8/8/8/8 (trim TOP 2) | 9 |
| GLACIER X4 | B | 6/4/7/6/6 | 10/8/9/10/11 (trim GRP 2) | 9 |
| MERIDIAN GT | A | 7/7/8/7/8 | 10/10/10/9/10 | 5 |
| NOVALUX S | A | 9/9/9/8/8 | 12/10/11/10/10 (trim TOP 2) | 5 |
| AEGIR LM | S | 11/10/12/11/10 | 12/11/13/12/11 | 3 |

- **The overlap, on the road** (audit-1 A1-2). The lists, lines and trims
  were set by MEASURED solo flying laps — `tools/fgt/field_sweep.py`'s own
  driver, the rivals parked — on four circuits, and `tools/fgt/tuning_laps.json`
  holds them, each with the five levels it was measured at (a lap is a
  function of the levels alone; `test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road`
  goes red if the catalogue no longer makes those levels). Stated rule:
  every car maxed within its list laps **inside the next class's stock
  band** — quicker than its slowest stock car, slower than its quickest
  (tolerance 0.5 % of a lap; every lap measured is in fact strictly inside)
  — and never quicker than any stock car two classes up; a maxed class-A car
  is never more than 0.5 % quicker than the stock AEGIR LM (measured: 0.0 %
  to 2.7 % slower — "some overlap", approached, not beaten) and quicker than
  the stock NOVALUX S; the AEGIR LM with its works parts is the quickest car
  in the game. Flying laps, seconds:

| car | SUNSET BAY stock / maxed | SAKURA RING | PINE RIDGE | RED MESA |
|---|---|---|---|---|
| PICO 13 | 54.63 / 46.02 | 49.67 / 39.80 | 71.95 / 63.30 | 53.32 / 42.62 |
| SPARRA RS | 51.80 / 45.93 | 46.75 / 39.72 | 68.78 / 63.70 | 50.17 / 42.53 |
| HALCYON C | 47.75 / 40.98 | 42.00 / 34.78 | 64.57 / 55.95 | 45.00 / 37.35 |
| BISON V8 | 45.53 / 41.15 | 38.32 / 34.72 | 62.35 / 56.27 | 41.33 / 37.42 |
| GLACIER X4 | 46.68 / 40.78 | 41.62 / 34.60 | 62.33 / 55.47 | 44.62 / 37.20 |
| MERIDIAN GT | 42.45 / 38.82 | 36.37 / 32.15 | 57.85 / 53.45 | 38.95 / 34.92 |
| NOVALUX S | 40.18 / 38.25 | 33.47 / 31.95 | 55.23 / 52.47 | 36.27 / 34.55 |
| AEGIR LM | 38.03 / 36.82 | 31.95 / 30.75 | 52.12 / 50.68 | 34.45 / 33.28 |

  What the driver measures: on these circuits TOP is worth 2–5 % of a lap a
  level, GRIP 0.4–1.3 % (SUNSET BAY, PINE RIDGE) or ~0.2 % (the fast SAKURA
  RING and RED MESA), ACC ~0.25 %, BRK and HND next to nothing — so the
  bars a part fills on BRK or HND are felt by a player in the turns more
  than they move this careful driver's lap. The overlap is calibrated on
  TOP and GRIP.
- **The rule** (`menu.asm mn_mask_levels`, the one place a player car's
  levels are made — the garage, the shop's preview, the race's orders):
  levels = clamp(stock + every fitted part the car's class takes, 0,
  ceiling). The shop (`fgt_shop_n` / `fgt_shop_rows`, `shop_part`) lists
  the car's class's own parts, then the NEXT class's greyed — what the next
  class opens; nothing from the classes below (an S car sees its three);
  no car: class C's. It will not sell a part the car's class cannot take,
  and its preview is the car worked out again with the part's bit set, so
  it shows exactly the capped result. A guard behind it (`shop_gain`): a
  part whose preview would raise no level shows NO GAIN, no power or weight
  "after" figure, and is refused — the catalogue never makes that case
  (tested by patching the ceilings in the console's ROM memory). The
  rivals are unchanged (stock + their tune step, up to 15): their fields
  are phase 2's.
- The driving tables are unchanged: the five levels still select the rows.

**Manual gears** (an option, kept with the career). The automatic box picks
the gear from the speed as 64ths of the car's top speed (second from 17,
third from 29, fourth from 41, fifth from 53). With manual chosen the gear is
the player's — R up, L down — and that table is only what the speed would
like: faster than the gear held reaches, the engine is on its limiter and
pulls nothing; in too high a gear it labours, its pull halved for each gear
too many (twice at most). There is no bonus for changing gear yourself; it
is there to be driven. A press is one gear on either console (§4).

**The rocket start** (round 4; the owner: "a short acceleration boost if
you hit start accelerating between the last beep and start"). The throttle
FIRST PRESSED in the window from the last start beep (the third light, 59
ticks before the green) to the green, and still held at the green, gives
the car three quarters of a second (45 ticks, `FGT_BOOST_TICKS`) of 0.020
texel a tick² more pull (`FGT_BOOST_ACC`; a HALCYON C pulls 0.022 off the
line, so about twice its own): 0.9 texel a tick (54 km/h) more at the end
of it. The size is the owner's ("it should be pretty obvious when you nail
the start time as you accelerate away from the pack"), measured against the
grid neighbours in real starts (the round-4 remediation record): from
mid-grid a nailed start passes the car beside and a row ahead within the
first second (+21 to +31 texels on it at one second on three circuits,
where a plain start is 3 to 12 texels behind it) and is 57–75 texels
(three grid rows) up on a plain start at two seconds; from pole the
quickest rival, which passes a plain start in a second and a half, is
held off. From the back the car directly ahead in the column (two rows,
40 texels) is in the way, and the gain is what reaches its tail (+15 to
+18 texels). The first size (0.010 for 30 ticks) drew level with the car
beside at one second and no more. B held since before the beep earns
nothing (it is not a press in the window), a second press in the window
spoils it (no reward for mashing), and letting go before the green loses
it. It is read as a level each race tick (`fgtr_rocket`), so a PAL frame's
second tick sees no new press and the window is 60 ticks — one second — on
either console; the boost is tick-for-tick the same on both. The cue is the
tyres spinning up: `rocket_squeal`, queued on the first racing tick (the
green's own frame has the start's cue), a normal-priority, uninterruptible
effect, so it takes the engine's effect channel at once while `count_go`
holds the other, and holds it 0.40 s NTSC / 0.38 s PAL (24 / 19 frames).
The engine note is gone for about 0.45 s (27 frames NTSC, 22 PAL: the
squeal, then a two-frame effect that takes the voice before the engine's
next grain — the round-4 race audit-2 N9; the remediation-1 record said
0.38 s). The first build queued the low-priority
`tyre_squeal`, which the driver drops while both effect channels are busy:
it sounded 0.63 s after the green, after the boost (audit-1 A1-2). No
on-screen indicator (the owner). Cost: a dozen cycles a grid tick and a test
of `US_BOOST` in the player's tick.

### 1.2 What the rivals do

The rivals do not steer. On every circuit the build bakes three racing lines
and two lanes (`tools/fgt/lines_bake.py`), each with its own speed profile,
and a rival FOLLOWS one (`engine/features/fgt_race/fgt_lines.asm`): its
state is a station on the lap (L / S texels of centre line, 15.98–16.01 on
the six circuits) and a fraction of one, the line it is on, and how far off
that line it is. Its position each tick is the line's point at the station
plus the way to the next one times the fraction (a byte multiply an axis);
its speed rises by its own acceleration row toward its line's pace for the
cell it is in, and falls toward it at 0.1 texel a tick², and it runs that
many texels of centre line a tick. Nothing it does is physics: the player's
car alone steers, pedals and slides (and, after the flag, drives itself home
on the centre line: `fgtr_ai`). The owner's words this is built from:

> "Instead of trying to actively drive these cars along one fixed path, we
> should predefine several paths the cars can follow, including fixed speeds
> at which they move." / "A car knocked off course needs to continue to
> accelerate forward and nudge its way back into its line, it shouldn't make
> hard unnatural turns … pre-built maneuvers it can choose from to get back
> on course." / "Same thing for passing other cars … pre-baked options for
> passing on turns or straightaways that the cars can use to pass each other
> when needed." / "Have the slower, less tuned cars take wider, unoptimized
> turns, while the faster cars hold the inside and make it harder for the
> player to pass."

**The data, per circuit** (two ROM claims, `fgt_lines_st` and
`fgt_lines_cell`, every circuit's section at an offset `fgt_lines.inc`
lists):

| section | per | what |
|---|---|---|
| H | station | the chord's heading to the next station, 256ths of a turn. The centre at station i is the checkpoint of its block of sixteen plus sixteen texels along each chord after it: the 8.8 forward unit (`fgt_sin`) is the 12.4 step, so the kernel's centre costs two table reads a station. The bake picks each byte so the point stays within 0.34–0.62 texels of the true centre; the right of travel is the tangent's, half-way between two chords (`fgt_sin` holds it exactly) |
| checkpoint | 16 stations | the true centre, 12.4 |
| D0..D2 | line × station | the three lines' offsets from the kernel's own centre, quarter texels |
| lanes | station | two constant offsets, 11 texels either side (the grid's columns less a texel): shared by every circuit |
| V0..V4 | line or lane × cell (2 stations) | speed, 32nds of a texel a tick, centre-referenced, from the line's OWN curvature (the reference car's sqrt(A_LAT × R), a braking pass along its own length): the minimum over the cell and the next |
| P0..P2 | pair of lines × cell | passing window: how many cells from here the two lines stay 15 texels apart or more |
| WS | waypoint | the station where a follower reaches it (40 texels before it, as the player's waypoint box does) |
| curves | — | the maneuver S-curve ((1 + cos πx) / 2, 256 bytes), its slope, and the run for a move of M quarter texels, GENTLE and FIRM |

**The lines.** Each is `side × (lane + (bend − lane) × smoothstep(1 −
distance to the nearest bend / 160))`, Gaussian-smoothed (σ 48 texels) and
clipped, four times, to the room the FLOOR leaves: the road's half width
less 11 texels, and never nearer the floor's own first grass, sand or wall
texel than 8 (read off the map along the right of travel, the least over
3σ either way, then smoothed — so a line held off a narrow place bends
gently). INSIDE: 12 texels toward a bend's inside, 8 on the straights on the
next bend's inside side. MIDDLE: 5 inside, 8 on the straights on the other
side. WIDE: 10 out wide, 8 on the straights on the outside. Every texel of
every line and lane, and six texels either side, is on road, kerb, start or
pit as the kernel draws it, on all six circuits, with every surface patch
counted as the grass it was drawn as.

**Lines by pace.** A rival's line goes by its grid place, and every grid is
its field's measured pace order (§ The field): the two quickest (cars 5 and
4) INSIDE, the middle car MIDDLE, the two slowest WIDE.

**The start maneuver.** Each car leaves the grid on its column's LANE (the
slot's few sixteenths onto it on a FIRM curve), so nobody crosses the road
at the green. Four stations past the line it takes its own line — at once if
that is in the strip of road it is already in (a nudge), else when that
line's strip is clear from two stations behind it to two ahead and the
player's car is not in it either (from three behind to five ahead: the
player is a car like the rest — round 4's race remediation-2; the 64-texel
box this replaced never fired, `fgtl_pnear` answering "far" whatever the
distance). A QUICKER car on that strip (further up the
grid, which is the pace order) level with it or just ahead: it gives way —
drops back 0.25 texel a tick under that car's pace until two stations behind
it (or, held under its pace by traffic, three ahead of it), then takes the
line. A slower car there: it holds its lane to get ahead of it — for 32
stations; still level then (a train can hold it there), the SLOWER car gives
way, dropping back to three stations behind it as a pass's yield does, so
the grid's order (the pace order) is the order on the road — rivals of a
field's pace gaps seldom pass one another, and a quicker car that gave way
itself spent the race behind the slower one. (If the slower car is busy —
passing, giving way, in a maneuver, or still on its own lane — the quicker
one gives way after all.) Not a pass (not counted). And from the grid to
48 stations past the line a car never draws level with the car one place
up the grid: with it less than two stations ahead it is held a little
under its speed (`fgtl_form`) — a car quicker off the line, or on the first
straight, that got ahead at the start held a quicker car up through the
bends for the race (GRAND FINAL, ROOKIE CUP 2). Pole is never held. A car in a maneuver (a merge, a pass, a rejoin) still
follows whoever is ahead on the strip it is crossing, on its turn.

**Knocked off the line** (contact: `fgtr_collide` → `fgtl_px/mx/py/my`). A
texel's push across the road moves the car's offset by the right of
travel's component (never more than 28 texels from the centre, so never more
than 28 + 12.25 = 40.25 texels from its own line — the bake's largest line
offset is `FGT_LN_DMAX`, 49 quarter texels, and the kernel asserts the sum
fits the maneuver's byte multiply); a running maneuver is dropped and the car
is held where it was pushed for 8 ticks — still following the car in its way
(it keeps the car it was following, and looks again on its turns through the
hold: blind for the hold, a car that touched the back of a slower one drove
on toward its own pace into it, re-arming the hold — 71 contact ticks on end,
the baked-lines audit-2 A2-2) — then rejoins: one S-curve run over
64, 128, 256 or 512 texels of its own travel, the shortest whose steepest
slope across the road (πM / 2 run) is within 0.075 (GENTLE, 4.3°) at 4
texels a tick and over or 0.13 (FIRM, 7.4°) under (a move of more than 32
texels takes the 512-texel run). The curve's offset is the move's size times
the curve, an unsigned product shifted before its sign goes on (it was a
signed 16-bit product: a car pushed more than 32 texels off its line jumped
64 texels to the other side of the road when its rejoin began — audit-1
A1-0). Its pace target does not change through it: it keeps accelerating.

**Passing and following** (a follower's turn, one tick in four). The car in
the way (`fgtl_seek`): the nearest follower level with it or 1–3 stations
ahead in the same strip of road (within 14 texels across, whatever its
line); or, level or 1–2 stations ahead in another strip, one whose line comes
within 15 texels of this car's in fewer than 6 cells (the bake's passing
window for the pair — the same line: one of them is off it, going back) —
LEVEL meaning the same station, the car further into it ahead (as far: the
one further up the grid). A car passing this one is not in its way (it gives
way); a car GIVING way to this one, dropped back or going home is, like any
other (unseen, one level with it ground against it and both slowed to a
crawl: audit-2 A2-3). FOLLOW it: its speed; a station behind in the same strip, 0.25 texel a
tick under it; level with it, or a station behind on a line that meets this
one's, three quarters of its speed — so that where the lines meet it is
behind, not beside (two rivals level on converging lines ground together
for 1.5 s, audit-1 A1-1). A car in another strip is followed, never passed.
In the same strip and two stations or more behind: its own pace not 1/16
texel a tick over the pace THAT car would have here — on this car's line and
cell, its own share of the code and its own top speed, less its easing
(`fgtl_here`): not its speed (a car slowed by a train it follows is no
slower a car), nor its pace where it is (a car a few stations ahead is
braking for a bend this one has not reached) — FOLLOW. Quicker: PASS on
whichever OTHER line stays apart from the slower car's longest from here,
when that window W is 12 cells or more AND long enough to get by in at the
pace it has over that car, d: d × (W − 8) × 2 ≥ (gap + 4) × its pace
(`fgtl_reach`, one byte multiply: a car barely quicker does not begin a pass
it could not finish, a much quicker one takes a shorter window), the line's
strip is clear of the slower car and of everyone from 3 stations behind to 5
ahead, and of the player's car (`fgtl_pstrip`) — of the other lines, the one
with the longest window whose strip is clear (it looked only at the longest:
a car behind a slower one on INSIDE, the next car of a train on MIDDLE,
never passed though WIDE was free) — onto that line on the FIRM
change-of-line curve, carried between the two lines as they are where the
car is. A passer, and a car dropping back or waiting to go home, follows
whoever is in its way on the strip it is in, as any car does. Four stations
clear ahead: back home (cutting in where the strip is clear from 3 behind to
5 ahead) — a PASS, counted in `US_PASSN` when the move home ends. Fewer than
8 cells of window left and not by: drop back — 1 texel a tick under the
other car's speed while it is ahead, under its PACE when level with it or
behind (it now drops back behind a give-way there, and under its speed the
two held each other down), never under 1.5 — to 3 stations behind it, or
until it is a station or more AHEAD of it (nothing to drop back from: in a
train it held the give-way for 7 s); then it is no longer
held under that car's speed (it follows whoever is ahead) and goes home as
soon as its own line's strip is clear from 2 stations behind to 2 ahead — a
car further ahead on it is followed (it waited for the strip to clear from 3
behind to 5 ahead, at the passed car's speed less a texel a tick, and
crawled at 1.5 texels a tick for up to 14 s — audit-1 A1-2). A pass dropped
back from is not counted (audit-1 A1-9). Every pair of the three lines has
its own windows: on a straight a pass is a move to the other side of the
road, in a bend taking the other line through it.

**Held up: let by** (the owner: rivals "pass each other when needed"; the
remediation of round 4's race side, and its remediation-2). A car a few
per cent quicker than the one ahead never had a window long enough to get
by in at that difference: with the pace swapped round on a grid the
quicker cars ran as a train behind the slow ones for laps (audit-2 §7). So:

- *Genuinely quicker* (`fgtl_meas`, remediation-2: a car 2.9 % SLOWER a lap,
  quicker only in one bend, asked to be let by and the car ahead lifted for
  19 s — race audit-2 N3). Every other turn a car on its line measures its pace
  against the car directly ahead of it (the nearest rival 0–24 stations
  ahead on the lap, whatever its strip: `CF_PCAR`) at the place it is — its
  own pace less that car's pace there (`fgtl_here`), held to ±127/256 —
  into a running mean 128 measures (every other turn: 17 s) deep (`CF_PACC`, 128 times the
  mean). Another car ahead starts it, and the held-up count, again.
- *Held up* (`CF_HELD`): up a turn while quicker than the car in its way
  here, down a turn in sixteen with nobody in its way, and not run down at
  all once it has reached `FGT_LN_PATIENCE` (45 turns, 3 s) behind that car
  (a slower car pulls three to five stations clear on each straight and is
  caught in each bend).
- *Asking* (`fgtl_asks`): held up `FGT_LN_PATIENCE` turns behind the car it
  measures against, `CF_PACC` over twice its own pace (a mean of 1/64 of it,
  1.56 %: the owner's "genuinely held up" is about 1.5 %), and that car not
  just in front of the player's car (`fgtl_pfront`, N8: the player behind
  it, within the 64-texel box and two strips across). Then its pass may
  begin on a window long enough at its pace over that car PLUS an eighth of
  that car's pace, with the passing line's strip clear from ONE station
  behind (not three: in a train behind a slow car the cars behind on the
  passing line held every pass at the front of it — they follow it into
  their strip as they follow any car), and the passed car lifts by that
  eighth for as long as the pass lasts (`CF_LET`, renewed on each of the
  passer's turns — not while the player is just behind it — run out eight
  ticks after it ends or gives way).
- *Giving up, once* (`CF_ABRT`, `CF_PGAP`): a pass that is not a station
  nearer by after `FGT_LN_GAIN` turns (64, 4.3 s) gives up (a passer caught
  behind a third car ran level with the car it was passing for 20 s); a
  pass given up is remembered — that car, the window it had, whether it was
  asked for — and not tried again on that car with a window no longer,
  unless it is now asked for and was not then; forgotten when that car is
  out of touch (not within two stations behind to 24 ahead) or a pass gets
  by (the GRAND FINAL's reversed field: a 0.7 %-quicker car pulled
  alongside and dropped back every lap, the passed car lifting each time).
- A car a station or less behind the car it follows, or level with it,
  brakes at twice the line's rate (a quicker car three stations behind a
  slower one reached a hairpin with more speed than the car ahead could
  shed, and touched it).

Measured (remediation-2, `tests/fgt_lines_cases.py swap`: the field's pace
reversed at the green): see the record, `docs/audit/forge_gt-round4-race-
remediation-2.md` §2. In the fields as designed (grids in pace order) a car
is seldom held up, and asks only if it is genuinely quicker.

**The player's car, seen** (remediation-2; race audit-2 N4: a player
alongside a rival was ground against for 4 s and shoved it onto the grass —
the rivals did not see the player; remediation-3: its station tracked). The
player's car follows no line, so its station on the lap is TRACKED
(`fgtl_ptrack`, in car 0's follower fields, which the player's car never
used): a tick in four its point less the centre line's at its station along
the tangent (two byte multiplies; a station's length on, the next station;
8 texels behind it, the one before), a tick in four across the road (two
more), and on the ticks between its run carried on by its speed; 128 texels
off the centre line on an axis (far off the circuit, or put back by a
rescue) it is lost — no rival sees it — and looked for again from its
waypoint every 16 ticks, found only if its point is near that station (a
car parked off the circuit, "found" on the seat alone, was a car at rest
on the road's centre for that tick and rivals braked for it). Measured against an independent slab search on the ROM's
geometry (a sweep race of ROOKIE CUP 3): the right station on 98 % of
frames, the rest the station either side at a boundary, the run into it
within 0.4 texel on average, across within 1 texel. A follower places it
against its own station by the two stations (`fgtl_prel`: no multiply;
remediation-2's version, the point projected on the follower's own tangent,
cost four byte multiplies a look and was looked at every other turn).
Then it is a car like the rest: in the follower's strip, a car's length to
seven stations ahead (`FGT_LN_PSEE`: further than a rival is looked for — it
may be far slower than any rival, or stopped), it is followed (`fgtl_pway`,
every turn; within two stations a little under its speed, at two its speed,
further a quarter texel a tick over it a station — it closes in — and
braked for at twice the line's rate, `fgtl_tick`); straight in front of the
follower (within 9 texels across) inside a car's length it is followed too
(remediation-3: a rival closing on a slowed player's car in a bend held its
speed there and ran into it for 186 ticks — the held-car construction, §
"The player's car, passed"); with the follower off its line (pushed, or
rejoining; 2 texels or more) and the player level with it (12 texels
behind to two stations ahead) anywhere in the strip its rejoin crosses, the
follower does not begin its rejoin until the player is clear — at its own
speed, it does not slow (`FL_PWAIT`, `fgtl_tick`: the owner's "a car
knocked off course needs to continue to accelerate"); a merge, a pass and a
pass's cut back home wait while the player's car is in that strip
(`fgtl_pstrip`, three behind to five ahead). A player beside a rival on its
line (overlapping, not straight in front) is not in its way: the rival
holds its line and its speed (no lift for a car alongside on a straight;
the contact pushes them apart), and nor is one behind in its strip
(dropping back in front of it held both down: a jam).

**The player's car, passed** (remediation-3; the owner's decision: rivals
pass the player's car when genuinely quicker, by the rule they let each
other by). Since the rivals followed the player's car (N4) a leader caught
behind it never got by: the stock car with the sweep's driver won ROOKIE
CUP 3 and STREET CUP 3. Now the player's car is the car directly ahead
like any other (`fgtl_meas`: its pace over it is its own pace less the
player's SPEED — the player's car has no pace — into the same running
mean), and a rival held up behind it in its strip passes it
(`fgtl_pass` @pl) by the let-by's rule only: held up `FGT_LN_PATIENCE`
turns, genuinely quicker (`fgtl_asks`: CF_PACC over twice its pace), two or
three stations behind it, on the other line with the longest window
against the line the player's car is nearest (`fgtl_pline`), the window
long enough at its pace over the player's speed (`fgtl_reach`), that
line's strip clear of every rival from a station behind to five ahead and
of the player's car (`fgtl_pstrip`). Never bolder than a rival-rival pass
(an unasked one needs only to be quicker here), never through it (the
following above; the cut back home waits for the player's car to be clear
of its strip); the player's car is never asked to lift. A pass on it that
gains nothing gives up (`FGT_LN_GAIN`), and is not tried again on a window
no longer (`CF_ABRT`, as on a rival — always asked, so no "asked now"
exception; the running pass's window is kept in `CF_PGAP`'s high byte, so
a pass begun on another car no longer wipes the record, and only getting by
the car it names clears it); a passer already ahead of it carries on rather than drop back
in front of it, and one level or behind drops back if the player's car
steers onto its line. Measured with the player's car HELD on the quickest
rival's line at 0.6 of that rival's pace (`tests/fgt_lines_cases.py
pslow`): on ROOKIE CUP 3's longest straight the rival caught it, began its
pass 4.5 s later and was four stations ahead and home 9.6 s after catching
it; in GRAND CIRCUIT's curviest stretch with no passing window (130
stations) it followed through it and got by 37 s after catching it, 7 s
after the stretch; never a tick of contact, never a wheel off the road
(the remediation-3 record §2).

**Pace you can predict.** `tools/fgt/lines_model.py` repeats a follower's
speed arithmetic tick for tick from the ROM's own bytes and the car's
AISPD, AITOP and acceleration row, and the kernel's geometry (the centre,
the right of travel, a line's point) from the blobs alone. A rival's lap
with clear road is a number the build knows (§5).

**Drivers.** A rival is a car and a driver, and a driver is two shares: how
much of the line's advised corner speed is taken (scaling AISPD), and how
much of the car's top speed is used (AITOP).

| driver | corners | top speed |
|---|---|---|
| ACE | 104 % | 100 % |
| CHARGER | 100 % | 99 % |
| STEADY | 97 % | 97 % |
| TOURER | 93 % | 95 % |
| NOVICE | 89 % | 92 % |
| BRAKER | 102 % | 94 % |
| SPRINTER | 91 % | 100 % |
| CRUISER | 96 % | 93 % |
| LEARNER | 86 % | 89 % |
| RACER | 101 % | 98 % |
| VETERAN | 99 % | 96 % |
| STAR | 103 % | 98 % |
| HOTSHOT | 102 % | 97 % |
| PILOT | 98 % | 97 % |
| SMOOTH | 100 % | 96 % |
| CLUBMAN | 95 % | 94 % |
| ROLLER | 94 % | 96 % |
| TIDY | 101 % | 95 % |
| KEEN | 101.6 % | 95 % |
| SHARP | 101.6 % | 98 % |

**Catch-up, one way only.** A rival eight waypoints or more ahead of the
player (about 400 texels) has its pace eased by a sixteenth, twenty-four or
more by an eighth — worked out once a station with the pace (`fgtl_pace`).
Nobody behind the player is ever sped up, and a leader the player closes on
stops easing. Rivals do not buy parts as the career goes on: an event's
field is fixed, so money spent on the car is always felt.

**Difficulty: NORMAL / HARD** (round 4; the owner: "a hard mode that will
definitely try your patience"). An option kept with the career (OPTIONS,
LEVEL: NORMAL / HARD; `OPT_HARD` in the options byte). NORMAL is the game
as it was. HARD is four things, none of them a run-time cost beyond a test:

- **A faster field.** Each event has a HARD field of its own
  (`gen_game_data.py HARD_FIELDS`, the same five slots and paints, designed
  by `tools/fgt/field_design.py --hard` from the same exact laps): the pole
  car a lap 2.5 % quicker than the best of the bracket's drivers in the
  stock car, on NEON HARBOR than every car a new career brings there with
  two parts, and on the first three events than every buy a new career's
  12,000 CR allows (the remediation: what the purse bought WON the first
  HARD event before); of cars 1..4 three quicker than the sweep's driver
  (targets +2, +0.5, -1, -2 % a lap, no two within 0.8 %), so the stock car
  is off the podium and the class car with no parts cannot win. Measured
  (whole races): the purse's quickest buys (the PICO 13 with CLOSE RATIOS
  and SPORT EXHAUST, the SPARRA RS with SPORT EXHAUST and LIGHT SEATS) are
  2nd or 3rd in each of the first three HARD events, never 1st, by every
  bracket driver (the remediation record §2.4: on the podium, so the career
  goes on — at 900 CR a second place); the SPARRA RS with five parts that
  include CLOSE RATIOS (9,900 CR more: about eleven second places) wins all
  three; the stock car is 4th. The round-4 measurement for the later events
  (the class car with six cheap parts and the full-brakes driver wins ten
  of twelve, 4th on WORLD GP 2 and the GRAND FINAL) was on the kernel before
  the rival remediation and was not repeated. A HARD
  rival may be tuned past the catalogue's 0..3 (to 5; the levels stop at 15)
  so the last events' pole cars can be quicker than an AEGIR LM at tune 3.
- **No catch-up.** Nobody is eased, however far ahead (`US_NOCATCH`).
- **Run-off that bites.** The player's car is held to 96 km/h on grass and
  60 on sand (132 and 84 on NORMAL).
- **A rescue that costs.** After a rescue (SELECT or the automatic one) the
  car is held at rest for a second (`FGT_HARD_HOLD`) before the throttle
  works.

**The all-out circuit** (round 4; the owner on NEON HARBOR, the fourth
circuit a career meets: "those cars should go ALL out there, full speed,
like I do"). On a circuit listed in `ALL_OUT_TRACKS` (NEON HARBOR) the
rivals are never eased (the catch-up is off on NORMAL too) and every
rival's driver takes the line's corners at its pace or more and uses all of
the car's top speed (corners / top: `FLATOUT` 100 / 100 %, `RUSH` 101,
`FULL` 102, `PUSH` 103, `ACE` 104, all at 100 % of the top speed:
`field_design.py drivers_for`; and, for these fields, seven quicker in the
corners: SURGE 1.06 … MANIAC 1.20, the round-4 remediation). The fields
there (the owner: "NO car reachable from a new profile with one or two
parts" may win): the pole car at least 1 % a lap quicker (`ALLOUT_LEAD`)
than the quickest lap measured on the circuit by any car a new career has
by then — every car of the event's class or a lower one (the ones a new
career reaches with up to six replays of the events before; a car of the
next class is "a better car") — with its best two parts, by every bracket
driver, and by the stock car with any driver (`reach_*` laps in the laps
file, one flying lap each, measured solo). On STREET CUP 1 the quickest is
the GLACIER X4 with INTERCOOLER + RACE CAMS, 62.57 (late-braking), and the
pole car an AEGIR LM RAZOR, 61.87; on PRO TROPHY 3 the NOVALUX S with
INTERCOOLER + RACE COMPOUND, 56.52, and an AEGIR LM t3 DEMON, 55.40. Cars
1..4 against the stock car's sweep laps as elsewhere but allowed 106 % of
its top speed (`PASSABLE_ALLOUT`). Measured, whole races: every such car is
2nd, from the back and from the front row (the quickest 2.3–5.9 s behind
the leader); a car with four parts or the next class's car with two wins
(by 4.3–5.3 s); the stock car is 2nd, the leader 21.5–37 s up the road. This
drops, there only, the rules that the stock car is 2nd by a second or two
and that a better driver in it can win. And the Dog-Leg's middle leg is
480 texels (was 320): flat out through it is a quarter of a second slower
than braking in STREET CUP 1's car (it was as quick); in a quicker car — a
NOVALUX S, a MERIDIAN GT, a fully upgraded HALCYON C — riding the walls
through it is still quicker (round-4 audit-1 A1-1; the walls are as the
owner wants them).

**The grid by the last finish** (round 4: "track the last finish position
of the player's car, and place them there on the starting grid"). The
results page writes the place to the career (`SV_LAST`, byte 53 of the
save block; the checksum covers it); the next race (any event) puts the
player on that place's slot (1 = pole), and the five rivals on the other
five in pace order, the quickest the front-most free slot (`fgtr_slot`). A
career's first race, and a save from before round 4 (byte 53 is 0), start
at the back as before. The rivals' lines go by car (pace order), as before;
their lanes by their slot's column. The badge starts at the grid place.
The start maneuver reads a rival's place in the pace order from its car
number, and the rivals stay in pace order round the player's slot, so it
holds wherever the player starts: from pole and from mid-grid on six
circuits, with and without a rocket start, on NORMAL and HARD, no two
rivals touch, none leaves the tarmac or is put back, and every one is on
its own line within 3–7 s (the round-4 race remediation record §1). Since
remediation-2 the rivals see the player's car (§ "The player's car,
seen"): in the start test's seven starts (pole, mid-grid, rocket, PRO
TROPHY 2 on HARD from mid-grid) 0–2 rival ticks of contact with it in the
first 30 s (before: up to 29 in these starts, and 96 with a rival shoved
onto the grass for 156 ticks on PRO TROPHY 2 HARD — race audit-2 N4).

**The field.** Each event's five rivals are chosen against the car the event
is meant for — the class's cheapest, with no parts — with
`tools/fgt/field_design.py`. A rival's lap alone is exact arithmetic
(`lines_model.py` from the ROM's bytes: parked laps agree with it to within
0.05 s, §5), so a field is designed, not estimated, and the old estimator's
three correction tables (EVENT_BIAS, PLAYER_BIAS, LEADER_BIAS) are gone with
it. The one measured input is the stock car's clean laps for each scripted
driver, alone on the circuit (`field_sweep.py E --solo --laps --driver D`,
kept with the ROM it was measured on in `tools/fgt/field_design_laps.json`):
nothing in it depends on the fields in the tree (audit-8 A8-3).

- Cars 1 → 4 (back of the grid → second): 10.5, 8, 5.5 and 3 % slower a lap
  than the sweep's driver as nearly as the catalogue allows, each at least
  1.5 % slower than the car ahead of it on the grid (no near-ties: the grid is
  the pace order and stays it — audit-8 A8-4), none reaching more than 97 % of
  the stock car's top speed (there is no slipstream), at least three
  different cars or tunes and four different drivers in a field.
- The leader (pole): placed in RACE time, from whole races on the emulator
  (`field_design.py --adjust`, from `field_sweep.py --laps` races with the
  sweep's driver and each driver of the bracket): behind the bracket's
  quickest race and ahead of the sweep's driver's. The catch-up eases a
  leader well ahead of the player, so a leader's lead follows a slow player
  (about a second at the flag); what a better driver must beat is its
  UNEASED pace. Where no bracket driver's race beats the sweep's driver's,
  the stock car's second place is kept.
- Eleven drivers were added between the nine (RACER … SHARP): a leader has to
  sit in a window of a second or less, and the nine left gaps of a third of
  a second a lap.
- Reproducible: cars 1 → 4 are what `field_design.py --design
  --keep-leaders` gives against the leaders in the catalogue
  (`test_fgt_tools.py::test_every_field_is_the_designers_own`), and each
  leader is what `--adjust` placed from the races named in the impl record
  (`docs/audit/forge_gt-lines-impl.md` §4).

Measured on the final build (`field_sweep.py --laps` whole races with the
event's stock car and no parts, NTSC, one race each; `--parked 2`: the
player taken off the circuit at the green, every rival's first flying lap):

| event (circuit) | field, back → pole (driver) | parked flying laps, back → pole (s) | stock car, sweep's driver: place, leader ahead at its flag | best of the bracket | pack driver (never pulls out) |
|---|---|---|---|---|---|
| ROOKIE CUP 1 (SUNSET BAY) | LEARNER, CLUBMAN, BRAKER, HOTSHOT, ROLLER | 60.20, 59.20, 57.33, 56.07, 55.00 | 2nd, 112.7 s, leader +0.53 s | 2nd late3, 112.2 s, leader +0.02 s | 3rd, 114.9 s, leader +0.92 s |
| ROOKIE CUP 2 (PINE RIDGE) | LEARNER, KEEN, VETERAN, BRAKER, LEARNER | 83.07, 78.00, 75.87, 74.47, 72.40 | 2nd, 147.8 s, leader +0.93 s | 2nd brake, 147.9 s, leader +0.65 s | 2nd, 148.4 s, leader +1.05 s |
| ROOKIE CUP 3 (SAKURA RING) | CHARGER, TOURER, KEEN, HOTSHOT, NOVICE | 52.20, 51.20, 50.33, 49.40, 46.93 | 2nd, 143.2 s, leader +0.32 s | **1st** late, 142.4 s, by 0.37 s | 2nd, 144.9 s, leader +1.00 s |
| STREET CUP 1 (NEON HARBOR, all out; round 4's remediation) | SURGE, BLITZ, STORM, SURGE, RAZOR (an AEGIR LM) | lines_model: 81.27, 79.67, 77.63, 75.83, 61.87 | 2nd, 224.2 s, leader +36.82 s | 2nd late, leader +31.27 s | 2nd, leader +38.28 s |
| STREET CUP 2 (RED MESA) | ROLLER, VETERAN, KEEN, STEADY, TOURER | 45.73, 44.73, 43.60, 42.60, 41.53 | 2nd, 128.0 s, leader +0.95 s | 2nd brake, 127.9 s, leader +0.77 s | 2nd, 127.3 s, leader +0.85 s |
| STREET CUP 3 (GRAND CIRCUIT) | KEEN, HOTSHOT, BRAKER, HOTSHOT, RACER | 82.13, 80.13, 77.73, 76.33, 72.80 | 2nd, 221.9 s, leader +1.12 s, 1 % off | 2nd late3, 224.4 s, leader +1.55 s, 2 % off | 2nd, 222.1 s, leader +0.92 s |
| PRO TROPHY 1 (SUNSET BAY) | TIDY, ACE, STEADY, KEEN, CRUISER | 47.00, 45.73, 44.73, 43.73, 42.87 | 2nd, 175.1 s, leader +1.33 s, 1 % off | **1st** late3, 171.7 s, by 1.43 s, 1 % off | 2nd, 174.6 s, leader +0.22 s |
| PRO TROPHY 2 (SAKURA RING) | SPRINTER, NOVICE, PILOT, HOTSHOT, BRAKER | 40.27, 39.67, 39.00, 38.20, 36.40 | 2nd, 148.6 s, leader +0.93 s | **1st** late3, 147.4 s, by 0.15 s, 1 % off | 2nd, 148.8 s, leader +0.88 s |
| PRO TROPHY 3 (NEON HARBOR, all out; round 4's remediation) | ACE, FURY, STORM, MANIAC, DEMON | lines_model: 68.90, 67.30, 65.73, 63.97, 55.40 | 2nd, 252.3 s, leader +28.97 s | 2nd late, leader +21.55 s | not run |
| WORLD GP 1 (RED MESA) | ACE, CRUISER, SMOOTH, HOTSHOT, VETERAN | 40.07, 39.07, 38.33, 37.53, 36.40 | 2nd, 185.1 s, leader +0.82 s | 2nd late, 186.5 s, leader +0.48 s, 2 % off | 2nd, 184.8 s, leader +0.73 s |
| WORLD GP 2 (PINE RIDGE) | ACE, HOTSHOT, BRAKER, HOTSHOT, CRUISER | 57.93, 56.33, 55.07, 53.73, 52.07 | 2nd, 263.3 s, leader +0.68 s | 2nd brake, 263.5 s, leader +1.13 s, 1 % off | 2nd, 264.6 s, leader +0.72 s |
| GRAND FINAL (GRAND CIRCUIT) | KEEN, HOTSHOT, BRAKER, HOTSHOT, TIDY | 69.00, 67.47, 65.20, 64.20, 60.07 | 2nd, 363.5 s, leader +0.65 s, 1 % off | **1st** brake, 359.3 s, by 3.23 s | 2nd, 363.6 s, leader +0.58 s |

(The two NEON HARBOR rows are the all-out fields — §1.2 "The all-out
circuit" and the round-4 race remediation record §2.1 — measured on that
build. The other ten rows and the text below are the rollout's; on the
final build of round 4's remediation, with the rival kernel's fixes of
§1.2, the stock car with the sweep's driver is still SECOND on all twelve,
the leader at its flag within 0.26 s of the rollout's figure on each of the
ten — 0.75, 0.93, 0.33, 1.18, 0.87, 1.33, 0.92, 0.78, 0.73, 0.63 s: that
record's §4.) **Since round 4's race remediation-2** (the rivals see the
player's car, §1.2): the stock car with the sweep's driver WINS ROOKIE CUP 3
(by 0.23 s) and STREET CUP 3 (by 1.55 s) and is second on the other ten, the
pack driver wins STREET CUP 3 and PRO TROPHY 1 — the pole car, having caught
the player's car, follows it in its strip rather than driving into it, and
passes it only where its line leaves the player's strip (remediation-2
record §5). **Since remediation-3** a rival genuinely quicker than the
player's car, held up behind it, passes it by the let-by's rule (§1.2 "The
player's car, passed") — and the sweep is as it was to the hundredth or
two: ROOKIE CUP 3 and STREET CUP 3 still won (by 0.23 and 1.57 s). There the
leader is not quicker than the stock car over a flying lap (46.93 against
46.75–46.77; 73.18 against 72.02–72.35), only on the straights where it is
held behind it, and the sweep's driver runs between the lines, within 12
texels of all three, so no line's strip is clear to pass it on (the
remediation-3 record §2.3). Not rebalanced: the fields are being redesigned
with the tuning model.

The stock car with the sweep's driver was SECOND on all twelve, the leader
0.3–1.3 s ahead at its flag (the design's aim was 1.5–3 s: the catch-up
holds a leader about a second up the road from a slower player, so the
aim is not reachable this way — §8). A driver of the bracket wins six
(ROOKIE CUP 3, STREET CUP 1, PRO TROPHY 1, 2 and 3, the GRAND FINAL on
GRAND CIRCUIT), by 0.15–3.6 s; on the other six none of the three beats
the leader, and on STREET CUP 3 (GRAND CIRCUIT) none is quicker than the
sweep's driver even alone. The pack driver, which never pulls out to
pass, is on the podium in every event (second on ten, third on ROOKIE CUP
1, first on STREET CUP 1). Every grid is in its parked pace order, each
car a lap 0.6 s or more quicker than the one behind, each within 0.07 s
a lap of `lines_model`; no rival eased in a parked run.

---

## 2. The picture

```
   lines 0..23     HUD: BG3 text + OBJ (badge, speed, rev bar)
   lines 24..95    sky: BG2 512-px panorama, two parallax bands (HDMA BG2HOFS),
                   over a per-scanline COLDATA gradient; minimap on BG3
   ─ line 96 ───── the seam: BGMODE 1 → 7, TM switched, by split_band's two channels
   lines 96..223   Mode 7 floor, per-scanline perspective (2 indirect HDMA
                   channels into a 256 KB pose blob); the gradient continues
                   below the seam as distance haze; cars are OBJ
```

All eight HDMA channels are in use in the race: two for the mode/layer
split, two for the Mode 7 matrix, three COLDATA planes, one BG2HOFS.

### 2.1 The camera — one source

`tools/fgt/geometry.py` is the only place the camera is written down: a
pinhole 30.5 texels above the ground, focal length 192 px, geometric horizon
on line 81, the player's car on line 200 (49 texels ahead), far clip 390
texels at the seam. The pose blob, the cars' projection tables, the artists'
render elevations, the software preview and the tests' model of the picture
all import it. The engine reads the `.inc` it emits.

512 headings are baked (0.7° apart); row *p*'s C/D pair is row *p* − 128's
A/B pair, so one blob feeds both matrix channels.

### 2.2 Cars: 1.3 MB of frames through 16 KB of video RAM

A car is drawn from **33 view angles × 7 size tiers** (the other half-circle
is a horizontal flip), rendered from the Blender model at each tier's true
camera elevation. That is 231 frames a model, 1.3 MB for eight — against the
16 KB the PPU has for sprite tiles. So each of the six cars owns an 8 × 6-tile
slot of OBJ VRAM, and the frame it currently shows is copied there from ROM
by DMA in VBlank when its (tier, angle) changes: **one frame a VBlank**, the
player's car first, then the nearest car that is out of date. A car waiting
its turn keeps drawing the frame its slot holds at its new position, so
nothing blinks.

Projection is in the *player's* frame, in 12.4 fixed point with a two-range
reciprocal table (quarter texels near the camera, whole texels beyond 128):
a car alongside the player is placed to a sixteenth of a texel. Cars are
depth-sorted every frame — OAM index is sprite priority.

The sprite HUD borrows the same upload stage: when the start lights, the
position badge, the corner arrow or a banner change, the patch takes that
frame's upload and the cars wait one frame. There is one VBlank budget and
one owner. Wheel spokes and brake lamps are palette entries, written in
VBlank only on the frames a car's state changes (and not at all while the
race is paused).

**The showroom is a second set.** The menus' backdrops are drawn from a
camera 9° above the floor; the race's frames are drawn from 32° above. A
from-above car on a from-the-side turntable looked wrong and hung over the
panel below it as it turned (the owner's report). So the turntable has its
own frames: 33 angles a car rendered from the backdrop's camera
(`art/fgt/cars/showroom`), 64 × 32, packed 32 to a ROM window and streamed
into one OBJ slot the same way. Its test compares the slot with the artist's
strips and checks, over a whole turn of the smallest car and the longest,
that no pixel of the car reaches a panel.

### 2.3 The world: streaming a torus

A circuit is 512 × 512 Mode 7 tiles; the PPU's map is 128 × 128. As the
camera origin moves, the rows and columns entering the window are read from
the ROM world into work RAM during the frame and written at their wrapped
map position in VBlank — two rows and two columns a frame, which covers two
race ticks at the highest top speed in the game (the PAL case, §4).
Collision reads the same ROM world under each car, so the picture and the
surface cannot disagree.

### 2.4 Video memory, exactly full

| VRAM (words) | |
|---|---|
| `$0000` 16,384 | Mode 7: map (128 × 128) interleaved with 256 8bpp tiles |
| `$4000` 8,192 | OBJ: six car slots (288 tiles) + HUD/effects (224 tiles) |
| `$6000` 4,096 | sky panorama tiles (BG2, 4bpp) |
| `$7000` 1,024 | text font + the minimap's 32 tiles (BG3, 2bpp) |
| `$7400` 2,048 | sky map (64 × 32) |
| `$7C00` 1,024 | text map |

32,768 of 32,768 words. The minimap fits because a circuit's line crosses
only about a third of its 64 tiles: `tools/fgt/pack.py` keeps the distinct
non-blank ones (at most 23) and an 8 × 8 cell map.

OAM: 0..23 HUD (in front), 24..27 effects, 28..63 cars (six a car, nearest
first). CGRAM: 0 backdrop, 1..15 text, 16..47 sky, 48..127 floor, 128..223
one palette a car, 224..239 HUD and effects.

**The 34-sliver scanline limit** is not modelled by the allocator, and the
race does exceed it. Three tier-0 cars on a line are 24 slivers, a fourth is
32; when the player threads a pack, five cars can share a pair of scanlines:
38 slivers, measured on 9 of the 6,794 frames of the scripted podium race.
Past 34 the PPU drops the tiles of the *lowest-numbered* sprites on the line
— shown on the emulator, not taken from a document
(`test_past_34_slivers_a_line_the_ppu_drops_the_lowest_numbered_sprite`). So
the four effect sprites sit in front of the cars in OAM: a crowded line loses
a puff of smoke first. After that it is the top rows of the nearest car's
box, which are usually empty. What a player would see is a dropped sliver
that held something, so that is what the whole-race tests assert, on every
frame: the effects' OAM block is in front of the cars', and of the slivers
the PPU drops on an over-full line not one pixel is opaque (the sprites it
drops are worked out by its rule, their rows read from the tiles in VRAM).

### 2.5 The title and its power-on intro

The title is one 4bpp BG1 picture (896 tiles, eight palettes) with BG3 text
and sprites over it (§3, "The title's effects"); BG2 is the menus' panel
layer and is empty on the settled title. The power-on intro (§3, "The
power-on intro") borrows BG1 and BG2 for the SuperForge card — its scrolling
lines on BG2, its words on BG1 (BG1's map and tiles pointed at the card's
until the card has gone dark) — and puts the emblem on sprites in the second
OBJ name table. Its VRAM (words), as allocated:

| VRAM (words) | |
|---|---|
| `$0000` 8,192 | OBJ: the effects' name table (256 tiles), then the intro's (the emblem's ring quadrant at tile 256, its disc at 260, streamed) |
| `$2000` 14,336 | the picture's tiles (BG1) |
| `$5800` 2,048 | the card's lines, a 64 x 32 map (BG2 during the card; `fgt_title`'s claim) |
| `$6000` 2,560 | panel tiles (64) and the card's (92: a blank, the words', the lines'; BG1's tiles too during the card) |
| `$6C00` 1,024 | the card's words' map (BG1 during the card) |
| `$7000` | text tiles (BG3) |
| `$7400` 1,024 | the panel map (BG2: empty on the title) |
| `$7800` 1,024 | the picture's map |
| `$7C00` 1,024 | the text map (BG3) |

32,256 of 32,768 words. CGRAM: 0..127 the picture's palettes (during the
intro: black, the card's palette 1, or the picture's at a level), 128..175 the
effects', 176..255 the emblem's (palettes 3..6 the ring and disc k, 7 all
white for the flash). OAM: 0..57 the effects, 60..67 the emblem.

**The menus** (tuning phase 1 gave `fgt_show` both OBJ name tables, for the
class badges and the parts' pictures; the allocator laid the scene out as the
title's):

| VRAM (words) | |
|---|---|
| `$0000` 8,192 | OBJ (`fgt_sh_chr`, 512 tiles): the turntable's 64 x 32 slot (rows 0..3, streamed), the class badges (rows 4..7: four 32 x 32), the second band (rows 8..11: the four 16 x 16 badges in its first 32 x 32 slot, the three works parts' pictures in the other three — the badges' palette), parts 0..19's 32 x 32 pictures (rows 12..15 of the first table, 0..15 of the second — no 32 x 32 straddles the two) |
| `$2000` 14,336 | the backdrop's tiles (BG1) |
| `$5800` 1,024 | the title's card map (claimed in both scenes by `fgt_screen`; unused here) |
| `$5C00` 1,024 | the panel map (BG2) |
| `$6000` 2,560 | panel tiles (56 used of 64, the bars' ceiling ticks included) |
| `$6C00` 1,024 | the backdrop's map |
| `$7000` 1,024 | text tiles (BG3) |
| `$7400` 1,024 | the text map |

30,208 of 32,768 words. CGRAM: 0..127 the backdrop, text sets and panels;
128..143 the turntable's car; 144..207 the tags' four palettes (`fgt_sh_tpal`:
the badges, the badges dimmed, the parts, the parts dimmed); 208..255 free.
OAM: 0..1 the car, 2 its class badge, 3 the tune shop's part picture, 4..7
the four small class badges; nothing else in the menus. The tags' art
(14,336 B) and palettes (128 B) are uploaded on every load of the menu's
screen — the scene's enter and each reload a page change across backdrops
makes (`menu_load` → `fgsh_arm` → `fgsh_upload`) — under forced blank with
the NMI masked, never streamed (audit-1 A1-11: measured, the transition's
frame count is the same with it or without it); ROM: `fgt_badges` 4,096 B,
`fgt_parts` 10,240 B, `fgt_tags_pal` 128 B.

---

## 3. The program

`game/forge_gt/main.asm` composes kit features (scene manager, input, fade,
OAM runtime, split band, region, audio) with this rail's own. The code bank
is linked at `$80:8000` and runs in FastROM; ROM blobs are placed by the
allocator across 125 32 KB windows (`vendor/rom/lorom_4m.cfg`).

**Two code banks.** ROM0, the bank at `$80:8000` (32,704 B), holds the main
loop, the NMI, the menu and the race. Code that does not have to live beside
them is in **FARCODE**, window 126 linked at `$FE:8000` — FastROM like `$80`,
outside the allocator's windows (they are 1..125), 32 KB: the title scene
whole (`scenes/title.asm` and the files it includes, by their segment
directives) and the race's one-time arm routines (`fgtk_arm`, `fgth_arm`,
`fgtc_arm`, `fgtp_arm`, `fgtf_upload_pal` / `_chr` / `_seed`, `fgtx_arm`,
`fgtr_arm` with `fgtr_stats`). The rules, because `jsr` / `jmp` cannot
leave a bank and ld65 truncates a 24-bit label to 16 bits without a word:

- **into the far bank with `jsl`.** A routine with callers in `$80` keeps its
  name there as an entry — `name: jsl name_far / rts`, the same registers and
  widths in and out — and its body, `name_far`, ends in `rtl`. The title's
  enter / tick / exit are such entries (scene_mgr's tables hold 16-bit
  addresses).
- **back into `$80` through thunks** — `name_l: jsr name / rtl`, beside the
  far code that calls them (`fgtt_puts_l`, `fgtt_putc_l`, `fgtt_nmi_l` in
  `fgt_text.asm` for everyone). A macro that expands to a `jsr` (`SM_SWITCH`)
  is expanded inside a thunk.
- **DB stays 0** (banks `$C0`-`$FF` have no work RAM or I/O at
  `$0000`-`$7FFF`), so a far routine's own tables are read with long
  addresses (`lda f:tab, x`), or DB is set to the table's bank around a loop
  that touches nothing else DB-relative (`fgsc_scale`'s level table), the
  site marked `; FAR-LINT: ok — <reason>`.
- **VBlank work stays in `$80`**: the routines `sm_nmi_hook` jsr's are kept in
  `CODE` by their own files (`.pushseg` / `.segment "CODE"` / `.popseg`), so
  the NMI pays no long calls.

`make rom0-check` (`tools/fgt/rom0_check.py`, in `make gates`; tests in
`tests/test_forge_gt_rom0.py`) fails when ROM0 has fewer than
`FGT_ROM0_MARGIN` (512) bytes free, and holds the rules above from the debug
info ld65 writes beside the ROM: no `jsr` / `jmp` across the bank line, no
DB-relative access to and no 16-bit pointer to a far label. A finding inside a
routine nothing references or falls into (the title's copy of `fgt_screen`
has bar routines the title never calls) is reported, not failed. On the
integration build (`8f79ece8`) the move took ROM0 from 2,617 B free to
7,847 B (5,390 B in FARCODE). Measured against that build: a whole race
(WORLD GP 1, `frame_scan.py`) frame for frame the same on both consoles
(worst 219 of 262 / 270 of 312, after the flag 172 / 209); the race's setup
frame that runs the arms 2 lines dearer (65 → 67 NTSC, 127 → 129 PAL, of
262 / 312; NTSC's dearest setup frame, 106, is another and unchanged); the
title within a line; from power-on through the
intro, the title, a career and a race to RESULTS, VRAM / CGRAM / OAM equal
on every frame but seven forced-blank upload frames. With the engine-audio,
tuning and round-4 race branches merged on top, ROM0 has 2,513 B free; on
the int3 integration (those three and the capture-only silent build, plus the
boot's write of US_ENG_WAIT) 2,509 B.

| scene | features |
|---|---|
| title | `fgt_screen`, `fgt_text_bg`, `fgt_title` (the effects and the power-on intro) |
| menu | `fgt_screen` (image, panels, stat bars), `fgt_text_bg`, `fgt_show` (turntable) |
| race | `fgt_floor`, `fgt_persp`, `fgt_stream`, `split_band`, `fgt_sky`, `fgt_text_bg`, `fgt_text_pal`, `fgt_race`, `fgt_snd`, `fgt_cars`, `fgt_hud`, `fgt_fx` |
| global | `fgt_text` (the BG3 surface), `fgt_save`, ROM blob features |

What each feature directory serves is recorded in
`docs/09_feature_register.md` §3.1.

**The race tick** (`scenes/race.asm`): `fgtr_tick` (six cars: controls or AI,
grip, speed, move, surface, wall, waypoint, rescue; contacts; rules and the
running order; gear and revs; camera) → `fgsn_tick` (sound scheduling) → `fgts_tick` (stream) →
`fgth_stage` (a HUD patch, if one is due) → `fgtc_tick` (project, sort, pick
an upload, build OAM) → sky scroll → `fgth_tick` (text and HUD sprites) →
`fgtx_tick` (particles).

The kernel publishes the frame's **events** as a bit set (`US_EV`: countdown
light, go, lap, final lap, finish, wall, contact, gear change, pause, rescue) plus
the player's slip, gear and rev step. Sound, HUD and effects are consumers
of that word; none of them re-derives race state.

**Sound.** The driver plays two effects at once and takes ONE IO transaction
a frame — a command or a queued effect, the command first. The engine is one
voice: a sound effect that is a single sustained note on the car's looped
engine sample (five families — small four, V8, flat, smooth six, prototype —
each stock, turbo, exhaust or both; `tools/fgt/engine_voices.py`), started
when the race arms (`fgsn_arm`: the player's model and the KINDS of the parts
fitted pick it) and restarted only when an event has taken its channel and a
channel is free again. Its pitch is bent every frame it may be: `fgsn_tick`
works out the pitch from the rev step through the car's own curve (idle to
redline, a build-time table: no multiply) plus, for a third of a second after
the throttle is let go at revs, the lift-off pattern of the variant it plays
(a turbo's flutter — a factory turbo's too — an exhaust's dip and crackle:
shifts of the pitch, not a second voice); `main.asm` `fgt_engine_send`, the
last thing in the frame before
`Tad_Process`, sends it with the forked driver's `SET_SFX_PITCH` only when
nothing else wants the transaction and the pitch has moved by 1/256 of itself
or more (`Tad_QueueCommandIfIdle`; the driver reports which effect channel
plays it, `Tad_GetSfxIds`). The music's level, the pause and every effect
therefore always go first, and an engine command never waits into the next
frame. Cues go in the frame they happen; surface loops (squeal, kerb,
off-road) fill in behind on the other effect channel. The rev step comes from
a five-gear model (speed as 64ths of the car's own top speed, by the hardware
divider), and chases its target one step a frame — so a gear change is heard
as the note falling. At the flag the voice is released (`SET_SFX_PITCH`'s
release bit) in the first free frame of the fade. On a PAL frame that runs
two race ticks (every fifth, the dearest) neither the engine nor the rivals
send anything — the pitch waits a frame — which keeps the engine's cost off
the frames that set the game's margin (audit-1 A1-1). Its note starts on a
12 ms GAIN rise, not an instant key-on (A1-12).

**The rivals are heard.** A rival near the player — the larger of |dx| and
|dy| under 160 texels — is heard on the other effect channel, quieter
(at most about 6 dB under the player's engine, louder the nearer: `fgsn_rival`,
one pass over the five rivals' positions, no multiply): one near, its own
family's loop at the pitch its own curve gives for the speed it is doing
(the automatic box's map), dropping 54 cents as it passes (a 27-cent doppler
turn either way); two or more, a two-engine loop (`rival_pack`), pitched from
the nearest. `fgt_rival_send` plays it with what IO the engine leaves —
music, then the player's engine, then the rivals; a start only into a free
channel with the engine on the other, from silence; its volume faded with
the forked driver's `SET_SFX_VOLUME` (patch 0003) — and every event takes
the rivals' channel, never the engine's (the forked driver gives a
low-priority effect's channel to any new effect when both are busy); the
rivals fade back in when it is over. Measured: `docs/audit/
forge_gt-engine-audio-impl.md` and `forge_gt-engine-audio-remediation-1.md`.

**No song is cut.** The music has a level of its own (`main.asm`
`fgt_music_tick`). Across a scene change it is the screen's brightness: down
with the sixteen-frame fade-out, silent behind the blank frame, and back up
once the next scene's song is in. A change of song that cannot wait for a
scene's first frame is left "waiting" instead — the race's (the menu asks for
it as it leaves, because the race's first, busiest frames have no time for
the load), the flag's sting, the menu's song after RESULTS: the level then
falls in eight frames, is held at nought for two more, and then the load
starts. The hold is for the driver, which applies a volume only at its next
song tick: without it a song with a long tick was stopped at a third or a
half of its level (`test_every_circuits_song_fades_right_down_before_another_loads`).
A menu page that reloads its backdrop fades the screen without a scene
change, and the music is not touched. (A pause is the driver's own: it holds
everything, and resumes.)

**A song for each circuit.** `fgt_track_song` gives the coast, the mountain
road, the city at night, the desert, the short ring and the grand circuit
their own; the first build chose by circuit number modulo four.

**The place badge** ranks the player by lap, then waypoint, then distance
past the waypoint along the line (measured for one car a tick), and a rival
level with the player counts as ahead. Two cars level would swap that count
on every round of the measure, so the badge follows it through a leaky
tally: a count that differs from the place shown adds one, a count that
agrees takes one off, and at twelve the badge takes the count. A steady new
order shows in a fifth of a second, a contested one later, an even flicker
between the badge's place and another never; and the badge stays on screen
while its new tiles upload. Measured against the true order over 4,800
frames of driving in and out of the pack on each console
(`tools/fgt/badge_late.py`, audit-3's instrument): on NTSC a clean pass shows
in 0.28 s (median of five; the PAL run's passes are too tangled for a median
to mean anything); with no tolerance the badge differs from the true place
for 1.75 s (NTSC) and 2.3 s (PAL) at the longest, and only while cars are
level within a car length — counting those as level it is wrong on 0 and 5
frames; it is never two places out. It changes 7 and 9 times, at most twice
in a second, and never changes and changes back within twelve frames. Two
earlier shapes are recorded in the code so they are not tried again: twelve
agreeing counts IN A ROW starved in a pack (4.3 and 5.3 s stale, two places
out — audit-3 A1); a tally weighted by the count's distance hopped between
places two apart while two rivals ran level with the player (audit-4 B1).
The corner arrow stays up through a change of grade the same way.

**The career.** A 72-byte block (`forge_gt.inc` SV_*; 64 until format 4):
the magic word, a checksum, credits (BCD, added in decimal mode), four
garage slots each with a model, a paint and a 24-bit mask of fitted parts,
event progress and best places, the driver's three initials, the options
byte, (round 4) the place of the last race run (`SV_LAST`, byte 53: the
next grid's slot) and (format 4) the career's best lap on each circuit
(`SV_PB`, bytes 54..65: "Lap times and records" below); bytes 52 and
66..71 are spare. The battery holds **three** of them (216 bytes; slot *s*
at *s* × 72), each with its own magic word and checksum, and the
block is written to its slot on every purchase, sale, change of car, change
of option and result — except in a DEBUG session ("The code"), when nothing
is. A slot that fails either check is an empty slot — NEW GAME on the
DRIVERS page — never a half-read career. There is one copy of each: a write
torn by a power cut loses that career (accepted; see §8).

**The save format's version** (tuning phase 1; the owner: drop backward
compatibility). The magic word is 'F' and then the format's version
(`SV_VER`, byte 1; `FGT_SAVE_VERSION`, now **4** — 2 tuning phase 1, 3 its
remediation, 4 the lap times; the formats before them had 'G' there, "FG"),
and the checksum is seeded with the whole word. A slot of
any other version fails the magic check and is an ordinary empty slot: NEW
GAME, the NEW DRIVER page, and the first save writes the slot in the
current format. There is no migration and no path that reads old data
(the first release's career without initials, round 4's byte 52 and a parts
mask from before the class lists all went with it).
**Rule: bump `FGT_SAVE_VERSION` whenever the save format or the meaning of
any of its bytes changes** — a new field, a moved one, or a value read
differently (the parts mask was bumped for because a part's meaning for a
car changed). `test_a_slot_saved_by_the_previous_format_reads_as_new_game_and_is_overwritten`
holds the rule's behaviour, and `test_a_version_3_battery_reads_as_three_empty_slots`
holds it for a whole format-3 battery (three 64-byte careers at 0, 64, 128:
format 4's slots at 0, 72, 144 find no magic word there).

**Lap times and records** (the owner: *"I'd like to see us track each lap
time, then display them at the end of the race when you cross the finish
line. If you set a new record, either your personal record or a 'world
record' it should display that."*).

- *The splits.* The race clock (`US_CLOCK`: frames, seconds, minutes, in
  race ticks of 1/60 s, shown as hundredths ×5/3) runs from the green. When
  the player's car crosses the line to begin a lap — the crossing after the
  start's, in `fgtr_track` — a far call (`fgt_race.asm fgtr_lap_far`, which
  also raises the lap chime or the final-lap call it took over from
  `fgtr_track`) stores the lap just finished: the race time now, in ticks,
  less the race time at the last line (`US_LAPC`), into `US_LAPT[lap - 1]`
  (`US_LAPN` counting them; six at most, `FGT_MAX_LAPS`). "Now" is the clock
  **plus one**: `fgtr_rules` counts the crossing's own tick into the clock
  after the cars have moved, so the last lap ends on exactly the race time
  the clock stops at, and the splits sum to it (the first lap is from the
  green, so it holds the run from the grid to the line). Only while the race
  runs (phase 1): a car driven home after the flag that crossed again would
  not be a lap. The cost is that call on a crossing tick and nothing on any
  other; measured over whole races on both consoles in §5.
- *The board: on RESULTS, not on the run home.* The run home is race frames
  (NTSC 228 / PAL 280 lines at worst, of 248.9 / 296.4), its code is ROM0's
  per-frame code, and the HUD's text layer is full; RESULTS is a menu page
  drawn once, in its own loop, and its list held one item. So RESULTS's list
  panel is drawn across the screen (`menu_load`: the page has no car on the
  turntable to make room for), and `res_board_far` (FARCODE, `scenes/menu.asm`)
  writes into it: LAP TIMES, each lap `LAP n m'ss"cc` with the quickest in
  gold, TOTAL (the splits' sum: the race time), the career's PERSONAL BEST on
  the circuit and the COURSE RECORD with its holder's initials, as they stand
  after this race, and a gold banner a row — NEW PERSONAL BEST, NEW COURSE
  RECORD, both when both. The detail strip is as before (place, prize, TIME,
  an unlock). Because the list is not EVENTS', CONTINUE leaves through a
  blanked reload though the backdrop is the same. The total and each lap are
  rounded to hundredths separately, so the laps shown can add to a
  hundredth off the total; the ticks themselves add exactly.
- *A personal best* (`SV_PB`, one word a circuit in the career's block: its
  best lap in ticks, 0 = none yet; each of the three careers its own). The
  race's quickest lap is a new one when the career has none there or it is
  quicker (an equal lap is not); it is written to the block, which the
  RESULTS page saves with the prize.
- *The course records* (`CR_*`, a 40-byte block of its own, claim
  `fgt_rec_ram` beside the careers): for each circuit the record lap in ticks
  and the three initials of the career that set it — the cartridge's, shared
  by every career, like an arcade's high-score table. Its own magic word ('R'
  and `FGT_SAVE_VERSION`) and checksum, by the careers' rule. Read into work
  RAM (`US_REC`) once at power-on (`fgsv_rec_boot_far`, FARCODE); if it
  fails either check — a new battery, or one from an earlier format — work
  RAM gets the SEEDS, marked to be written, and they reach the battery with
  the next save (nothing is written at power-on: a DEBUG session may
  follow). A record beaten writes the lap and the career's initials into
  `US_REC`; `fgsv_save` writes the block only when it changed (so a torn
  write while buying a part cannot take the records with it). Erasing a
  career clears every byte of its slot — its bests with it — and never
  touches the records. There is no way to reset the records short of a
  blank battery; one could be a held combination on DRIVERS asked twice like
  an erase (not built: §8).
- *The seeds* (`tools/fgt/rec_seeds.py`, a build step: `build/fgt/fgt_records.inc`).
  Each circuit's first record is the quickest flying lap any rival on that
  circuit is designed to run — every event held there, its NORMAL field and
  its HARD field, each rival on its grid place's line, worked out by
  `lines_model.py` from the build's own blobs as `field_design.py` does —
  plus 1 %, rounded up to a tick. The holder is that rival's driver: the
  first three letters of the driver's name (`gen_game_data.py DRIVERS`,
  invented words). The Makefile makes it from `gen_game_data.py`, the lines
  and the stat tables, so when the fields or the rivals' pace are
  re-balanced the seeds follow. On this build: SUNSET BAY SHA 0'41"35, PINE
  RIDGE ACE 0'50"86, NEON HARBOR STO 0'55"70, RED MESA ROL 0'35"23, SAKURA
  RING CHA 0'35"55, GRAND CIRCUIT STA 0'58"48 (`rec_seeds.py --show` says
  which rival each is). They are HARD's leaders' pace: something to beat,
  not something a stock car beats.
- *DEBUG sessions.* The laps are timed and shown and held against the
  career's best and the stored records, and the banners show; nothing is
  saved (`fgsv_save` writes nothing). The session's career is a work-RAM
  career like any other, so its best lap there moves with it; the course
  records are the cartridge's and a DEBUG race only compares against them —
  `US_REC` is not changed, so another career chosen in the same session sees
  the stored records.

**DRIVERS, NEW DRIVER, OPTIONS.** Three more pages of the same list-and-
detail menu. DRIVERS is where the scene now opens: it reads each slot into
the live block to show its initials, purse and car, A plays the one under
the cursor and Y erases it — asked twice, like a sale, and any other press
takes the question back. An empty slot leads to NEW DRIVER, the era's
entry screen: the three letters in a row, the one being set in gold between
an up and a down chevron. Up / down turn it round the alphabet (held, it
repeats), left / right move between the letters, A moves on (and on the last
letter finishes), START finishes from any letter; nothing is written to the
battery until then, so B from that page leaves the slot empty. (The first
version had three list rows turned with left / right; the owner: "a simple
entry screen where up-down changes the letter and left-right changes your
position with Start to continue is standard fare for this.") OPTIONS
(from HOME) holds three switches, saved with the career: SPEED, km/h or mph
— the HUD's digits become km/h × 159 / 256 and its label MPH, and the tune
shop's catalogue is read from a second name table in which TYRES are TIRES
— GEARS, automatic or manual (§1.1), and (round 4) LEVEL, NORMAL or HARD
(§1.2 "Difficulty"). Left chooses the first value, right the second, A
changes the one under the cursor.
(from HOME) holds two switches, saved with the career: SPEED, km/h or mph
— the HUD's digits become km/h × 159 / 256 and its label MPH, the tune
shop's catalogue is read from a second name table in which TYRES are TIRES,
and every weight on the menus is in pounds (round 4; the owner: "Switching
to mph should also change from kg to lb on the weight menu") — and GEARS,
automatic or manual (§1.1).

**Weights in pounds.** The menus show a weight in one place, the detail
strip's WT line (`md_stats`: the dealer, the garage, the tune shop, and
DRIVERS through HOME's car), as a total and, where a part is on offer, the
total it would make (`WT 3439LB >3399`). With mph each total is converted
on its own: kg ÷ 0.45359237 (the pound's definition), rounded to the nearest
pound with a half up — in the ROM 2 kg + ((kg × 429125 + 2²⁰) >> 21), a
shift-and-add on the stack (`menu.asm mn_wt`), checked equal to the exact
rule for every kg from 0 to 4,095 (the heaviest car with every heavy part is
1,604 kg). Because the preview's "after" is the after-total converted, not
the before-total plus a converted part, it is exactly the figure the garage
shows once the part is on; the difference of two shown pounds can be a pound
off a part's own weight in pounds, and no part's own weight is shown.

**The code.** On the title screen, ten presses, each on its own:

    ←  ↑  ↓  →  ↑  ↓  →  ↑  L  R

— the five gears of an H gate on the d-pad (first: left, up; second: down;
third: right, up; fourth: down; fifth: right, up), then the two paddles. It
is checked press by press (`title.asm title_code_tick`): any other press
starts the count again (from one, if it is the code's first press), START,
A or B leave the title as always (none of them is in the code), and no other
page listens, so it cannot happen in ordinary use of the title or the menus.
When it lands the final-lap fanfare plays, ALL CARS AND CIRCUITS OPEN appears
in gold under the prompt, the logo sweeps and every glint pops at once.

Its effect (the owner, after the first build saved an opened career: *"Disable
saving and don't save the career. That makes it play like a true debug mode
where you have to buy the car you want to test out and upgrade it each
time."*): a **DEBUG session** for the rest of that power-on (US_CODE, cleared
only at power-on/reset; there is no other way out).

- **Nothing is written to the battery.** `fgt_save`'s `fgsv_save` and
  `fgsv_erase` write no cartridge RAM while US_CODE is set — every save point
  (a purchase, a sale, a part, a change of car, an option, a result, a new
  driver's initials, HOME's SAVE, HOME → DRIVERS) keeps the career in work
  RAM only. All of cartridge RAM (2 KB) stays byte for byte as it was before
  the code; after a power-off or reset every career loads exactly as before
  and nothing of the session remains.
- **Every career chosen is opened, in RAM** (`menu.asm mn_open`, from
  DRIVERS' A on a career and from NEW DRIVER's finish): every event unlocked
  (SV_PROG = 11) and the purse raised to 5,000,000 CR if it held less (every
  car ten times over). An existing career is its battery copy plus that
  opening — its own cars, parts, options and best places as saved; its
  battery copy is untouched. A new career is a debug career that never
  reaches the battery: its slot stays as it was (NEW GAME on DRIVERS). Leaving
  HOME for DRIVERS drops the session's career (DRIVERS reads the slots into
  the block), so a career chosen again opens afresh from its battery copy:
  cars and parts are bought anew each time, as the owner asked.
- **On screen:** HOME's SAVE row is greyed out (the dim text set locked
  events use) and reads DEBUG MODE, and the cursor never lands on it (the
  list stops one short; A on SAVE is refused too, should it ever be reached).
  Nothing else on the menus announces it (the owner: *"Gray out the save
  option and have it say debug mode. That's all you need to do for on screen
  notice."*). Y (erase) on DRIVERS is refused with the deny sound, as on an
  empty slot.

Prices, prizes and the cars' handling are the game's own.

**The title's effects** (`engine/features/fgt_title`, data from
`tools/fgt/title_fx.py`, made from the converted title picture so the
sprites sit on the pixels the PPU draws). All sprites, opaque, OBJ palettes
0..2; OAM 0..5 the glow, 6..9 the glints, 10..57 the sweep:

- *The sweep.* 48 16x16 sprites hold every coloured pixel of the logo's
  letters lit within its own colour. The OBJ window hides them except inside
  two slanted bands (12 px, a 4-px gap, 4 px; a pixel left every two lines).
  The window comes from one indirect HDMA channel (WH0..WH3, mode 4) that
  reads a ROM blob holding the window words of every line at every band
  position, so moving the bands is one pointer a frame, written into the
  back one of two 16-byte tables and swapped in through the scene manager's
  channel shadow. The bands cross in 105 frames of every 256, the first as
  the fade-in ends — counted in frames, so every 4.3 s for 1.75 s on NTSC
  and every 5.1 s for 2.1 s on PAL. (Measured: the HDMA's first entry count is the picture
  row the run starts on.)
- *The glints.* A four-point star in three sizes (16x16, 16x16, 32x32) pops
  for 18 frames on the left headlight, the right headlight, the rear rim and
  the rear wing, 32 frames apart, after each sweep.
- *The glow.* A two-pixel ring round PRESS START's glyphs in eight colour
  bands; the eight colours are turned one step every four frames in VBlank
  (15 a second on NTSC, 12.5 on PAL), a warm wave; the ring blinks with the prompt.

Cost, measured with the frame-cost stamp (US_LOAD_V; audit-1's figures over
900 title frames, NTSC and PAL alike): the title's settled work ends 13–28
lines into the frame (10–16 before), the song-loading frames 171–174 lines
(167–168 before), the frame a code press lands on 34; no frame missed. The scene leaves the OBJ window off and
its sprites parked for the menu. Other ideas, built and not:
[`title_ideas.md`](title_ideas.md).

**The power-on intro** (`engine/features/fgt_title/fgt_intro.asm`, the
card's layers `engine/features/fgt_screen/fgt_screen_fade.asm`, data
`tools/fgt/intro_fx.py`; the SuperForge card rasterised once by
`art/fgt/ui/intro_card.py` from the kit's own logo,
`art/fgt/ui/src/superforge-logo.svg`). The owner (round 4): *"Black screen,
roll in the SuperForge logo like it's a tire from off screen, then fade in a
background layer with our diagonal lines. Then fade that out and animate or
transform the logo so it morphs into the size of the tire's space in the
center of our splash screen while we fade in the rest of the SuperForge GT
title screen, then in the last frames, swap out the logo for the
tire/rims."* Round 2 (the owner, on seeing it): *"When the diagonal lines
fade in at first, can we have them animated so it's scrolling down and to the
left, at the same angle as the lines? Then, can we adjust the timing of the
logo's fade in and wheel move towards the car so that the logo reaches the
position of the tire on the car, then transitions into a wheel at the same
time as when the car splash screen starts to appear. Dont bring in the car
graphics until the logo has reached the position of the tire."* The title
opens on it at power-on and reset; no scene goes back to the title, so it is
seen nowhere else. Frames, NTSC (PAL plays the same frames: 1.2x as long):

| frames | s (NTSC) | s (PAL) | |
|---|---|---|---|
| 0–29 | 0.50 | 0.60 | black (the title song loads) |
| 30–101 | 1.20 | 1.44 | the emblem rolls in from off the left edge and stops in its slot, (206, 112): two whole turns, decelerating evenly (a car's roll to a stop) |
| 102–109 | 0.13 | 0.16 | still |
| 110–133 | 0.40 | 0.48 | the card fades in behind it: the dark panel with the diagonal lines across the whole screen, SuperForge and BUILD WORLDS IN 16 BITS. The lines scroll down and to the left along their own 45 degrees, one pixel left and one down every frame, from this frame until the card has gone |
| 134–193 | 1.00 | 1.20 | held (the lines still scrolling) |
| 194–213 | 0.33 | 0.40 | the card fades out; the emblem stays |
| 214–259 | 0.77 | 0.92 | over black — no picture — the emblem rolls left onto the car's front wheel, shrinking to the rim (an upright ellipse 17 x 32 px centred at (145, 132)) |
| 260 | | | the emblem is on the wheel (the first frame it is drawn there, to the pixel) and, on this frame, the title starts to fade in (level 1 of 16) and the emblem turns white |
| 260–262 | 0.05 | 0.06 | the emblem white, whole |
| 263–283 | 0.35 | 0.42 | the white emblem dissolves into the wheel: seven steps of three frames, each clearing another eighth of its pixels, as the picture comes up beneath it |
| 260–299 | 0.67 | 0.80 | the title fades in, 0 -> 16 (the emblem gone from 284) |
| 300 | | | the settled title, exactly as it opened before the intro existed (PRESS START from the top of its blink, the effects from their first frame) |

5.0 s on NTSC, 6.0 s on PAL (round 1: 289 frames, 4.8 / 5.8 s). START (or A or B, the title's keys) at any
frame goes straight to the settled title; that press does nothing else, and
the next one leaves the title as before. The code is entered on the settled
title only (its presses during the intro are not counted and do not skip it).

*What rolls.* The SuperForge logo is a 400 x 140 card: the words on the left
and a round emblem on the right — a ring and four coloured discs. The card
is not round and would not read as a tyre; the emblem is, and it rolls. Its
ring is the same at every angle and so is a disc, so turning the emblem is
moving the four discs round its centre: the emblem is eight sprites (the
ring's top-left quadrant as a 32 x 32, flipped for the other three; a 16 x
16 disc, one palette a disc) and rotation = distance rolled / radius
exactly, at any angle, with no rotated art. Rejected: Mode 7 (one layer, so
the picture could not fade in round the emblem on its lines), and
pre-rendered rotations (ROM; 7.5 KB was free in the allocator's windows when
this was built, ~100 KB counting the three windows still unopened).

*"Our diagonal lines."* The SVG's own background: faint diagonal lines over
its near-black panel. That is the clearest match for "a background layer
with our diagonal lines" behind the logo (the GT logo's speed bars are
horizontal, and they are the title's, which fades in later). The card is
extended to the whole screen; the lines are drawn one pixel wide at 45
degrees every 24 px (the SVG's are 0.4 px at this scale — the SNES's pixels
would lose them — at 44 degrees, 27 px apart), in the SVG's stroke colour at
full strength (the SVG has it at 50 % opacity: 41,33,49 on the panel's
16,16,24 on screen, which a television would lose; the audit's A-5).

*The lines scroll* down and to the left at their own angle: one pixel left
and one down a frame (60 px/s each way on NTSC, 85 px/s along the line; 50
and 71 on PAL). A line moving along itself does not look as if it moves, so
the lines are long dashes — 24 line pixels from one dash to the next, 18 on
and 6 off, each line's dashes half a dash on from its neighbour's — and it
is the dashes that travel down-left. The pattern repeats 24 px down-left, so
the scroll step wraps at 24 (HOFS 0..23, the map row on the first line
24..1) and the layer's map is 64 x 32: the visible window never reaches the
map's edge, so there is no seam (24 does not divide 256, so a 32 x 32 map
would show one). The words are
rendered from the SVG's own text elements (cairosvg 2.7.1; the PNG is the
committed source, because the text depends on the fonts of the machine that
rasterises it).

*The wheel.* The car's front wheel, under the flank at the picture's centre:
its rim is the bright ellipse centred on the corner (145, 132), 17 px across
and 32 high (the effects' glint list calls the highlight on it "the rear
rim"; the car's nose, with both headlights, is to its left). The emblem's
ring ends at radii 8 x 15.5 (mid-stroke, a 1.3-px line), its discs scaled
with it. The move eases in and out (a smoothstep), so its last frames move
less than a pixel: the frame it is first drawn on the wheel is the arrival,
and the move snaps the rest of the way there — the title never waits on an
emblem that has visibly arrived. *The logo becomes the wheel:* from the
arrival the emblem is white (OBJ palette 7) for three frames, then dissolves
— seven ring and disc frames of its own, each with another eighth of its
pixels cleared in a fixed scattered order — while the picture fades in
beneath it, so the white logo breaks up into the rim and spokes as they
brighten; then the sprites are parked over the art's own wheel.

*Layers.* The card is two layers, so that only the lines move: the lines (the
panel and the dashes, two colours) on BG2, a 64 x 32 map of their own,
scrolled in VBlank; the words on BG1, over transparent, in the card's map —
BG12NBA points BG1 at the card's tiles (after the panel tiles, where BG2's
already are) and BG1SC at the words' map from the enter. One BG palette (1)
serves both: 0 transparent, 1 the panel, 2 the line, 3..15 the words'
coverage. On the frame the card has gone dark (the move's first) BG1SC,
BG2SC and BG12NBA go back to the title's and BG2's scroll to 0 / -1, all in
one VBlank — the picture on BG1, still black, and the empty panel map on
BG2. The words are cut from the committed card PNG (every pixel that is not
the panel or a line where `intro_card.py` drew them; a word pixel that sat
on a line is re-blended over the panel). The BG palettes are rebuilt at a
level 0..16 whenever the level changes — the card's palette alone,
everything else black, or the picture's (each channel × level / 16,
rounded; level 16 is the blob, copied unscaled) — and copied to CGRAM in
VBlank (256 B). The
emblem is drawn at 27 ring sizes and 16 disc sizes; each time the size
changes the new ring quadrant (512 B) or disc (128 B) is streamed in VBlank. During the intro the effects' OBJ window
is off (TMW 0); the settle turns it back on and restarts the effects' clock.
ROM: 33.5 KB of claims (emblem frames 19 KB, timeline 4.75 KB, card 9.0 KB).

*Cost* (US_LOAD_V, every frame, NTSC / PAL, lines of work after VBlank
began; no frame missed — the intro's frame counter moves one a frame and the
main loop writes its stamp once in every frame): black (the song loading)
170–172 / 169–171 of 262 / 312; the roll 19–184 / 19–182 (184 on its first
frame, the song's load and the first ring upload); the card, its lines
scrolling, 19–45; the move over black 19–25; the arrival and the title's
fade 12–123 / 12–122 (a frame that rebuilds the picture's 128 colours at a
new level costs ~100 lines); the settled title 13–28, as before. A skip
(START, A or B) costs one palette copy (level 16 is the blob unscaled, ~2
lines): pressed at any of ten points from the song's load to the dissolve,
no frame runs over, NTSC or PAL. `tests/test_forge_gt_intro.py`.

**The garage.** Four slots, eight cars: a full garage says so (GARAGE FULL),
and Y in the garage sells the car shown for 60 % of its price. The parts on
it go with it, so a sale asks twice: the first Y arms it and the detail row
asks (SURE? Y:), a second Y sells, any other press takes it back. The ONLY
car is never for sale (YOUR ONLY CAR): 60 % of a cheap car, after a part or
two, is less than any car costs, and a career with no car and no way to buy
one could not go on — the first sell rule allowed exactly that (audit-2 N1).

**Class on screen: the badge, the parts' pictures, the cap** (tuning phase
1; the owner: *"the player can feel but not see what [the class] is …
show sprites for what that component looks like, and add a class
indicator to the display that shows what class of car it works for … the
class display to the dealer window as well … a fancier font styling for the
class letter, not just our base font."*). All of it is OBJ over the
showroom's left side (`fgt_show` draws it, `menu.asm` says what):

- **The class badge** (32 x 32, OAM 2, at (8, 36)): a chrome italic racing
  letter — a bold face drawn for this game, sheared a quarter, coloured as
  airbrushed chrome (sky white, a dark horizon, warm ground), outlined and
  drop-shadowed — on a slanted plate with a chrome rim in the class's colour
  (C green, B blue, A red, S gold). It goes with the car on the turntable
  (`mn_show`), so it is on the dealer (the car on display), the garage (the
  car in the slot shown), the tune shop (the current car), HOME and
  DRIVERS; a page with no car shows none.
- **The part's picture** (32 x 32, OAM 3, at (60, 36), tune shop only): what
  the component looks like — the ECU's box and loom, a valve over its
  polished port, a camshaft, the turbo's snail, the intercooler's core, a
  silencer, a four-into-one manifold, two gears, a drilled flywheel, a wheel
  on a wide tyre, a treaded tyre, a slick, a coil spring, a coilover with
  its reservoir, two brake pads, a drilled disc and caliper, a bucket seat,
  a carbon bonnet, a roll cage, a rear wing — pixel art drawn in code
  (`art/fgt/ui/gen_tuning.py`, the 16 x 16 category icons' palette).
- **Which classes it fits** (four 16 x 16 badges C B A S, OAM 4..7, under the
  picture): lit where the part fits, the badge palette dimmed where not.
- **What the car cannot take** is on the list — so a player sees what the
  next class opens — but in the dim text set, its picture in the dimmed
  palette, the detail strip's last line NOT FOR CLASS C (the car's class),
  no preview on the bars, and A refused with the deny sound.
- **The cap** on each stat bar: the segment of the car's ceiling carries a
  gold tick in the gap after it, and the segments past it are closed (a dark
  hatch) — so a bar visibly stops, and why. The dealer shows each car's
  ceilings too: how far that car can be taken.

---

## 4. Time: 60 ticks a second on either console

A race tick is 1/60 s. On an NTSC console that is a frame. A PAL console
shows 50 frames a second, so the race scene runs a **sixth tick in every
fifth frame** (the kit's `region` feature reads the console's region line
once at boot). The PAL frame is a fifth longer, which pays for most of the
second tick; the rest comes from not doing twice what only the picture
needs — the first of the two ticks leaves the running order, the engine
note and the camera's pose to the second. Every car is stepped, bumped and
judged in both, so the race itself is tick-for-tick the same on either
console. (The gearbox runs in both: with manual gears its limiter and
labouring state is an input to the physics, and when it too waited for the
second tick a manual career's race on PAL drifted from the NTSC race —
audit-5 A5-1. `test_a_manual_race_is_tick_for_tick_the_same_on_either_console`
holds it.) The
second tick takes no edge-triggered input (a press is one press — a rescue,
or a gear on a manual box: `test_one_press_of_the_shifter_is_one_gear_on_either_console`
tries the press on every frame of the five), and events
are OR-ed into `US_EV` so two ticks in one frame lose none. The engine-note
cadence is counted in frames and corrected for the region where it is heard.

The kit measured that scheme as too expensive for its tightest rail; here it
fits, and it is exact for a kernel whose every rate is per tick.

---

## 5. Measured

All on the cycle-accurate emulator, from the shipping build unless a
profiling build is named. The tests cited re-measure them.

| | measured | where |
|---|---|---|
| Frames that overran in a whole race (NTSC), lights to flag | 0 | `test_forge_gt_race_rules.py` (both whole-race tests) |
| Busiest frame at the start (a full grid leaving the line) | NTSC 232 of 262 lines (88.5 %); PAL, a two-tick frame, 295 of 312 (94.6 %); both asserted under 95 % | `test_forge_gt_region.py`, `tests/fgt_region_probe.py` |
| Busiest frames after a rescue (the camera jumps; the map streamer and the cars' redraw both peak) | SELECT in the pack, the throttle held from the green. First event, pressed at every 4th (NTSC, 80 presses) and 6th (PAL, 54) frame from 100 to 420 after the green: worst 230 of 262 lines (87.8 %) and 277 of 312 (88.8 %). PINE RIDGE, where the cars' redraw is dearest, every 10th frame from 170 to 400 (23 presses each): 235 of 262 (89.7 %) and 269 of 312 (86.2 %). None over 95 %, none dropped. A car held against a barrier until the game rescues it: 213 and 262 | audit-3's `n2_explore.py start` (not in the tree); `tools/fgt/rescue_load.py`; ten of those presses, on both circuits, are asserted on each console by `test_the_frames_after_a_rescue_fit_too` |
| The same frames on the gameplay round's build (new fields, drivers, catch-up, the gear on the HUD) | the start: NTSC 230 of 262 lines (87.8 %), PAL 280 of 312 (89.7 %); the probe's ten SELECT presses on two circuits: worst 231 of 262 and 275 of 312; a car held against a barrier until rescued: 201 and 242; none dropped. The every-4th-frame scans of the two rows above were NOT repeated on this build | `tests/fgt_region_probe.py`, `tools/fgt/rescue_load.py`, both consoles |
| The same frames on round 3's final build (rivals' lanes and lines by grid place; line work one car on an even tick; the line's geometry precomputed) | the start: NTSC 228 of 262 lines (87.0 %), PAL 279 of 312 (89.4 %); the probe's ten SELECT presses: worst 223 of 262 and 265 of 312; the race's first frame, while the screen is still dark (setup: arming, four waypoints of geometry, every rival's first line), 244 of 262; none dropped | `tests/fgt_region_probe.py`, both consoles |
| **Mid-race** (audit-6 A6-3: the dearest frames were not the start but PAL two-tick frames with the pack together) | whole races scanned frame by frame (`tools/fgt/frame_scan.py`): WORLD GP 1, PAL **295 of 312 (94.6 %)** — the binding case now — and NTSC 236 of 262; STREET CUP 2, PAL 289; none dropped. Round 3's first build reached 297 and one overrun on these; round 2's code with today's WORLD GP 1 field, 306 — the field (the player driving through a bunched pack of big cars) sets this frame more than the code. Audit-7's remediation changed WORLD GP 1's three back cars: on the final build its worst is PAL 275, NTSC 213 (the A7-1 change alone left it at exactly 295 / 236); the dearest frame before a flag measured on the final build is STREET CUP 2's, PAL 289 of 312, NTSC 224 (STREET CUP 3 288, PRO TROPHY 3 283, the other changed fields 274–275 PAL) | `tools/fgt/frame_scan.py`; WORLD GP 1's first 20 s asserted on each console by `test_the_dearest_mid_race_frames_fit_too` |
| **After the flag** (audit-7 A7-1: every scan stopped at the flag; twelve frames after it the music tick loaded the podium sting — 276 bytes through the audio CPU's handshake in ONE frame, ~85 lines on top of the run home — and on a PAL two-tick frame that overran: one repeated picture) | the flag now shrinks the loader's slice to 64 bytes a frame (`FGT_STING_SLICE`; race exit restores the menu's 512): the sting loads over five frames at ~20 lines each. Whole races scanned on through the run home until the scene begins to leave (`frame_scan.py`), worst frame after the flag NTSC / PAL: ROOKIE CUP 1 171 / 227, STREET CUP 1 172 / 230, STREET CUP 2 166 / 227, STREET CUP 3 156 / 214, PRO TROPHY 3 174 / 234, WORLD GP 1 163 / 231, WORLD GP 2 174 / 235, GRAND FINAL 162 / 222; with EVERY frame after the flag made a PAL two-tick frame (`--two-ticks-home`, the worst whatever the phase the player crosses on): ROOKIE CUP 1 233, STREET CUP 2 227, WORLD GP 1 235, ROOKIE CUP 3 (cut to one lap) 240; none dropped. Before (the one-frame load): NTSC 226 (ROOKIE CUP 1) and 239 (STREET CUP 1) on the load frame; every frame after the flag a PAL two-tick one, seven races cut to one lap: 294–307 of 312 (five over 95 %), and PRO TROPHY 2 overran (one dropped frame) | `tools/fgt/frame_scan.py`; ROOKIE CUP 3 cut to one lap, through the run home, asserted on each console (PAL: every frame two ticks) by `test_the_run_home_after_the_flag_fits_too` |
| **Round 4's race remediation** (the rocket start's bigger boost, pole and mid-grid starts, HARD, NEON HARBOR's new fields, the rival kernel's hold-follow, give-way and let-by rules) | 27 whole races through the run home on fin0 (`frame_scan.py` with `--last` and `--rocket`, NTSC and PAL): NEON HARBOR, SAKURA RING and RED MESA, the sweep's and the pack driver, NORMAL and HARD, from the back with a rocket start and from pole: worst NTSC **227 of 262** (86.6 %), PAL **290 of 312** (92.9 %) — both ROOKIE CUP 3 with the pack driver from the back, the race the rival remediation found binding (289); after the flag 217; none dropped | the remediation record §6 |
| **Round 4's race remediation-3** (the player's car tracked on the lap and passed by the let-by's rule; a follower within six texels of its line on the tarmac without reading the floor) | 40 whole races through the run home on k9 (`0b7db690`; `frame_scan.py`, NTSC and PAL each): NEON HARBOR, SAKURA RING, PINE RIDGE and GRAND CIRCUIT, the sweep's and the pack driver, NORMAL and HARD, rocket and pole starts: worst PAL **282 of 312** (90.4 %; was 295 — ROOKIE CUP 3, pack, the start's two-tick frame), NTSC **226 of 262** (86.3 %); after the flag 220; none dropped. PINE RIDGE's merge stress (B + LEFT, frame phase 0–4, B + RIGHT, NTSC, rocket from mid-grid and pole): worst 271 of 312 (was 283) | the remediation-3 record §3 |
| **Lap times** (the split stored on the player's line tick by a far call, `fgtr_lap_far`; ROM `bf3b1aa2`) | STREET CUP 2 (RED MESA, three laps) through the run home, frame by frame: worst NTSC **225 of 262**, PAL **266 of 312**, none dropped; the four line-crossing frames (the start's and three laps') NTSC 193 / 147 / 120 / 128 against at most 212 / 162 / 152 / 163 in the 30 frames either side, PAL 239 / 195 / 126 / 115 against 247 / 203 / 195 / 214 — the call is lost in the frame's own variation. `frame_scan.py`: WORLD GP 1 PAL **280 of 312**, GRAND FINAL with the pack driver NTSC **228 of 262** — the int3 integration's worsts exactly; after the flag 219 / 168; none dropped. ROM0 2,509 → 2,467 B free (the wide RESULTS list box in `menu_load`, the far calls); FARCODE 5,480 → 6,512 B | `test_the_lap_hook_costs_no_frame_on_either_console` (`tests/fgt_laps_probe.py`); `tools/fgt/frame_scan.py 9` (PAL), `11 --noline` (NTSC) |
| PAL: frames that overran, 7 s from the start, full grid | 0 | same |
| PAL ÷ NTSC distance covered in 5 real seconds of throttle | within 1.5 % of 1.0 (asserted); the tick counts and the distance are identical | same |
| PAL ÷ NTSC heading turned in 2 real seconds of lock | within 3 % | same |
| Start lights, real time | 3.33 s on both | same |
| The race's VBlank work | ends by line 254 (VBlank is lines 225..261) over 2,400 frames each of three events, with a rescue every 400 | profiling build, `tools/fgt/vblank_probe.py` (a stamp at the hook's exit) |
| Uninitialised memory read | none on the paths walked: power-on → title → every menu page with and without a car → 7 s of racing | `test_forge_gt_frontend.py` — a path test, not a proof for paths it does not walk |
| ROM tick-for-tick against the Python driving model | exact, 10 car/part sets × ~390 ticks | `test_forge_gt_tuning.py` |
| Where the event's own stock car finishes, driven by a script (`field_sweep.py --laps`: follows the converter's line, brakes for its advised speeds, pulls out to pass on the side of the road the other car is not on; no parts) | the baked-lines rollout's final build: **2nd on all twelve**, the leader 0.3–1.3 s ahead at the flag, at most 1 % of a race off the road, no rescues. The bracket (`brake`, `late`, `late3`: later braking, more corner speed) wins six (ROOKIE CUP 3, STREET CUP 1, PRO TROPHY 1–3, the GRAND FINAL) by 0.15–3.6 s; the pack driver (never pulls out) is on the podium in all twelve. Every rival's own pace (`--parked`): every grid in its pace order, each car 0.6 s a lap or more quicker than the one behind, within 0.07 s of `lines_model.py`, no rival eased. The table is §1.2 "The field"; the earlier rounds' numbers (round 3, audit-7) are in the audit records | `tools/fgt/field_sweep.py --laps`, `--parked`; `test_every_field_is_on_the_grid_in_its_measured_pace_order`, `test_a_parked_run_is_uneased`; `docs/audit/forge_gt-lines-impl.md` §4 |
| **The baked-lines rollout's final build: whole races, frame by frame** (`frame_scan.py`, all twelve events, the sweep's driver and the pack driver, NTSC and PAL, lights to flag and on through the run home) | worst frame before the flag NTSC **239 of 262 (91.2 %)** (WORLD GP 2, pack), PAL **288 of 312 (92.3 %)** (ROOKIE CUP 3, pack); after the flag 181 and 234; none dropped in 48 races. The race's first frames from the menu's A (`--setup`, six circuits): worst 106 of 262 and 122 of 312. The frames after a SELECT rescue (two circuits): 173 of 262 and 210 of 312 | `tools/fgt/frame_scan.py`, `tools/fgt/rescue_load.py`; the table per event is `docs/audit/forge_gt-lines-impl.md` §6 |
| **After remediation-1** (the same 48 whole races, scratch `races.py`, every frame; and the start with the player driving into the merging field, B + LEFT / RIGHT held from the green, PINE RIDGE and WORLD GP 2, the PAL frame phase poked 0–4) | whole races: worst before the flag NTSC **240 of 262 (91.6 %)** (WORLD GP 2, pack), PAL **289 of 312 (92.6 %)** (ROOKIE CUP 3, pack); after the flag 189 and 229; none dropped. The start into the merging field: **PAL 293 of 312 (93.9 %)** (PINE RIDGE, car 2, B + LEFT, frame phase 2; and the region probe's B + LEFT with SELECTs, the same 293), NTSC 238 of 262; none dropped | scratch `races.py`, `fscan.py`, `e6_region.py`; `docs/audit/forge_gt-lines-remediation-1.md` §4 |
| What the five rivals cost a tick (the baked lines) | profiling build, whole races of STREET CUP 3 and GRAND FINAL, both drivers, both consoles: mean 29.8–33.0 lines, 99th centile 48–52 (the old steering AI: 49.6–50.0 and 53–54; the spike on one circuit 30.4–32.7 and 46–50); the race tick with sound mean 55.5–62.9 lines. The dearest race tick is the START: 1.4–2.3 s after the green, all five rivals mid-merge from lane to line — 105 lines NTSC (the rivals 80–81 of it; PAL two-tick frames 155–161); mid-race 85 (the rivals 62: all five stepping a station on one tick), against the old AI's 79–82. (The rollout's record had "183 NTSC / 119 PAL" as the rivals' worst tick: a stale pair of stamps on the race's first frame, not a tick — audit-1 A1-10; `rival_cost.py` now drops stamps outside the frame's own race-tick window.) After remediation-1 (the level / converging check, the pass feasibility test): STREET CUP 3 sweep NTSC mean 32.2, worst 81 at race tick 339 | `tools/fgt/rival_cost.py`, scratch `prof_probe.py` on the profiling build (`FGT_DEFS="-D FGT_PROFILE"`); `docs/audit/forge_gt-lines-remediation-1.md` §4 |
| A rival where its line's bytes say | every tick of 12 s on all six circuits, exactly; a rival's clear lap against `lines_model.py`'s arithmetic: within 0.07 s (parked runs), to the hundredth in `lines_watch.py` | `test_rivals_drive_exactly_where_their_lines_are`; the parked runs |
| **Round 4** (the grid by the last finish, the rocket start, HARD, NEON HARBOR all out; ROM `44bfb025`) | NORMAL: ten of twelve sweep races the base ROM's to the tick (place, every car's laps, the flags; NEON HARBOR's two changed by design); HARD: the stock car with the sweep's driver off the podium on all twelve, the class car with six cheap parts first on ten; frame scans of NEON HARBOR, RED MESA and SAKURA RING, both drivers, NORMAL and HARD, NTSC and PAL (24 races): worst NTSC 226 of 262 (86.3 %), PAL 288 of 312 (92.3 %), none dropped | `docs/audit/forge_gt-round4-race-impl.md` §2–§6 |
| Sprite slivers on a line | over 34 on about one frame in a thousand of the scripted podium race (38 at most); opaque pixels in the dropped slivers: 0, asserted on every frame of both whole-race tests | `test_forge_gt_race_rules.py`, §2.4 |

The frame budget is the tightest thing in the game. The binding case found
is a full grid at point blank range on a PAL two-tick frame: 17 lines to
spare. On NTSC it is a frame after a rescue on PINE RIDGE: 27. (Those are the
first round's build, searched hard. In round 3 whole races were scanned
frame by frame for the first time, and the binding case moved: a PAL
two-tick frame mid-race, the player driving through a bunched pack, 295 of
312 on WORLD GP 1 — 17 lines spare — see the table's mid-race row.) The race kernel is 66 to 75
lines a tick with six cars by the profiling build's stamps (a PAL two-tick
frame costs about 79 lines more than a one-tick one), which is why a PAL
two-tick frame does its picture-only work once (§4): the running order, the
engine note and the camera pose in the kernel, and the HUD sprites that only
follow the picture.

A rescue was the worst frame by far, twice. First the frame of the rescue
itself — 252 of 262 lines on NTSC, 297 of 312 on PAL — because the map
streamer's first fetch after the camera jumps (52 lines, against 0 or 1)
landed on the cars' dearest redraw; the streamer now waits two frames
(audit-2 N2). Then the frame it came back on — 259 and 301 for a SELECT in
the pack, where the cars' redraw has not settled two frames on; it now comes
back at half pace, one row and one column a frame for eight frames (audit-3
A2). Then PINE RIDGE, where the cars' redraw is dearer: 298 of 312 on a PAL
two-tick frame with the streamer already at half pace — so while it eases, a
two-tick frame does no streaming at all, and the particles and the HUD
sprites that only follow the picture hold still for those frames (audit-4
B4). These are searched cases, not a proof: the rows above say what was
tried, and three audits each found a dearer frame than the record had.

**VBlank.** The allocator's model for the race scene: 3,104 B of DMA in up
to twelve transfers, 4,512 B-equivalents with the per-transfer arm charge,
against the kit's measured 5,952 B a VBlank. On top of that the cars'
palette animation is up to eighteen colour words written by the CPU, first
in the hook, on the frames something changed. The arithmetic was then checked
against the beam (the table's VBlank row); what proves the uploads land is
the tests that read the destinations every frame of a busy start (car slots,
HUD patches, the Mode 7 map).

---

## 6. Tests

`tests/fgt_drive.py` wraps the scripted career (`tools/fgt/play.py`: the game
played through its pad on the lockstep harness) and adds readers for the
output regions. The tests assert on what the hardware was given — VRAM, OAM,
CGRAM, cartridge RAM, DSP registers, screenshot pixels — and where they can,
against a source the engine did not compute (the artists' files, the ROM
image, the catalogue, the camera module). Where an expectation is a mirror of
the engine's own rule (the tick-for-tick driving model), an outcome test
stands beside it; audit-1 showed why (a surface rule the mirror shared).

| module | what it pins |
|---|---|
| `test_forge_gt_frontend.py` (41) | the image; title upload against the art files; the prompt's blink in VRAM; START in the first second after power-on; dealer, garage (use; sell, asked twice; the only car refused; a full garage's refusal) and tune shop through refusals and purchases, with and without a car; panel text inside its panels; stat bars decoded from the panel map, with gain and loss previews; the turntable's 33 showroom frames against the artist's strips, inside the frame at every angle, on the garage, dealer and tune-shop pages; no sprite left over after a race; battery kept, tampered and virgin; **three careers in three slots of cartridge RAM**, independent byte for byte across power cycles, erased only on a second press, and (tuning phase 1) a slot of the previous save format read as NEW GAME and overwritten in the current one on the first save; the bars' ceiling ticks and closed segments; the initials set the era's way (up / down the letter, left / right the position, read off the text layer with the chevrons), repeating when held, and written to the battery only on START; left / right on OPTIONS choosing once when held; the options byte in cartridge RAM and the tune shop's names in each spelling; parts bought last-first with the levels the catalogue says; the new pages' text inside the panels; no uninitialised read on the paths walked (now through DRIVERS, NEW DRIVER and OPTIONS); round 4: **every weight on the dealer, tune shop and garage in kg and in lb** against the catalogue converted by the pound's definition, the preview's after-figure the garage's; **the title's code** — the fanfare on the DSP's effect voices, the gold line in VRAM, one career opened in cartridge RAM (every event, 5,000,000 CR, the dearest car bought, a power cycle), and a partial, wrong, random or menu-side entry opening nothing; **the title's effects** — the sweep's screenshot pixels exactly the logo's letters inside two bands at one position, 3 px a frame further each frame, the effect tiles and palettes in VRAM / CGRAM the tool's files; the glints' OAM runs centred on the headlights found in the picture; the glow's OAM with the prompt and its CGRAM wave; the title's frame cost (US_LOAD_V), no frame missed |
| `test_forge_gt_race_view.py` (26) | the Mode 7 map against the world file through forward / reverse / idle; **screenshot pixels of the floor band against a model built from the camera, the world, the tile set, the colours in CGRAM and the haze** on three circuits; the floor palette in CGRAM and the floor tiles in VRAM against the files (which is what makes those colours the files'); the floor texel under the player's car against its world position; the fade-in on the grid the race starts from; sky tiles and the panorama's measured parallax; every car's OAM box against the pinhole projection of its world position, and the angle it is drawn from; car slots against ROM frames; wheel-spoke and brake-lamp colours in CGRAM against each car's speed and pedals (and frozen in a pause); HUD text; the badge against a running order computed from positions alone — right when the player is clear, always on screen, at most four changes a second, never stale; digits, rev bar, lights sequence; the digits in mph (km/h × 159 / 256) with the MPH label and the gear's digit beside the rev bar, in both units; the corner arrow staying up through a change of grade; minimap and dots |
| `test_forge_gt_tuning.py` (22) | the ROM against the Python model tick for tick for ten car/part sets; a falsification test (each stat, two levels off, must be detected); and the outcomes a player sees — sprint, top speed read off the HUD, stopping distance, a held d-pad as an arc that scrubs nothing, braking into a corner without a slide, the handbrake's slide and its recovery, cornering grip, nose response, sector time; manual gears — each gear to its limiter and no further, one press one gear, a high gear labouring from rest, a low gear holding the car back, and an automatic career deaf to the shoulder buttons |
| `test_forge_gt_tuning_shop.py` (10) | tuning phase 1 and its remediation: per class, the shop's rows — its class's list, then the next class's greyed, nothing below, wrapping at the end — (text palette dim exactly when the class cannot take the part), the detail line (NOT FOR CLASS x / A: BUY), the FITS caption, the part's picture (the works parts' from the badges' sheet) and the four class badges in OAM, their tiles in VRAM against the ROM, the tags' palettes in CGRAM against the ROM, the screenshot's pixels; a part the class cannot take refused (career and battery unchanged); **every part bought alone through the shop on a stock car of its class raises US_LV and the bars by its whole line** (audit-1 A1-3: a part zeroed in the ROM turns it red); a car full of parts at its ceilings in US_LV, the garage's bars and the race's orders, the last part's preview its whole line; the NO GAIN guard (ceilings patched in the console's ROM memory: shown, no power/weight gain, refused); the dealer's badge for all eight cars and the bars' ticks at their ceilings; the garage's badge following the car shown |
| `test_forge_gt_race_rules.py` (22) | two whole races (podium / off it): events once and in order, lap readout, banners against the sheet, zero overrun frames, no opaque sprite pixel dropped on an over-full line, the music fading at the flag and on CONTINUE, results page, prize by place, unlock, battery; rivals leave the grid forward; line-wiggling scores no lap; a cut line is found again; wrong way; pause; the race clock's cap; barriers are solid; the start line and painted run-off drive as road; a car held against a barrier is rescued without gaining ground, and SELECT does the same on the grid and at speed; grass caps speed; the PPU's sliver-drop order; the quick cars hold the inside and the slow ones go wide (positions against the converter's path through the bends, from the twentieth second of a race: every car on a line outside every car on the next line in); every field's grid in its pace order, each car more than 0.1 s a lap quicker than the one behind it, measured on the emulator with the player parked (all twelve events); a parked run is uneased (no rival's CF_TGTE ever under its CF_TGT in those runs — audit-8 A8-3 b); the catch-up slows only a rival far ahead, by its rates (the kernel's target against the pace the blob's own bytes give, eased by the band's rate; the speed never over it but while coming down at the kernel's own rate), and never brakes it on a straight; the first event is a podium for its own stock car (a whole race); a manual box labouring on open grass is not rescued |
| `test_forge_gt_audio.py` (7) | music sounding in every scene; **which song is in the audio CPU's memory** on the title, in the menu and on each of the six circuits, against the export's own song data; the engine voice's pitch rising a semitone a rev step; pause silences the driver; the music fading with the screen on title → menu and menu → race, and holding through a menu page that reloads its backdrop; every circuit's song fading to under a tenth before another loads; the race hands the menu its song slice back — TAD's own transfer size 512 before the green, 64 after the flag, 512 on the menu's first frame (audit-8 A8-3 a) |
| `test_forge_gt_engine_audio.py` (49) | (the int3 integration: the engine-send state written before it is read, from power-on — the detector asked at HOME with those bytes zeroed at power-on; and the parts cases no career can buy since tuning phase 1 — BISON V8 / GLACIER X4 with an exhaust, AEGIR LM with a turbo and an exhaust — kept as constructed cases, the bits poked) the engine voice, read from the S-DSP: its VxPITCH every frame a point of the car's own curve (from `engine_voices.py`, not the ROM's table) and exactly it once the revs hold, three cars; the sample each car and parts combination plays (eight cases: the part KINDS, a factory turbo); a lift-off bending the same voice through the pattern of the variant it plays (a factory turbo flutters stock), and a stock car not at all; the restart's GAIN rise; the countdown and the rocket squeal over the engine, and the engine back after the squeal; with two events holding both channels the engine waits for one to END (the driver's own channel state); the rivals — one near in its own family at its own curve's pitch for its speed (five families), fading with distance and dropping as it passes, two near as the pack, and an event (five kinds) taking the RIVALS' channel, playing out, the rivals fading back in; the rivals' voice at its curve's pitch from the first frame it is heard, at a start and at a fade back in; an event taking the rival's channel when the rival is on channel 9 and the engine on 8; and, over whole races (two races, a pause, the flag, the sting, the results) on both consoles against a control build that never sends the pitch nor plays the rivals: every music command sent in its frame and the sequence identical, nothing waiting behind ours, every music channel's NOTES the same (the driver's own note count and each note's position, instrument and pitch, each within a frame; every song load asked for on the same frame, only the loader's ready a frame apart), no event ever ended early by the engine or the rivals, the song tick rate the same on NTSC and PAL |
| `test_forge_gt_region.py` (11) | NTSC and PAL probes compared in real seconds, full grid; the forty frames after a SELECT rescue in the pack, at eight moments, on each console; one press of the shifter at each of ten frame phases is one gear on both; a manual career's race tick for tick the same on both (every car's state and the gearbox, three 15 s races, one shifting through the gears) and the gear changing on the same ticks; WORLD GP 1's first 20 s scanned frame by frame on each console, none dropped and none over 95 %; a race's run home after the flag (ROOKIE CUP 3, one lap) to the scene's end on each console — on PAL every frame made a two-tick one — none dropped and none over 95 % |
| `test_forge_gt_lines.py` (25) | the rivals' baked lines: every line and lane on all six circuits on the floor's tarmac (patches counted as grass) as the kernel draws it from the ROM's bytes, and smooth; the INSIDE line slower through a fast bend than the centre line was (its own radius; 41 bends on four circuits); every rival placed every tick exactly where the blobs' bytes say (six circuits, 12 s each, the sweep's driver in the pack), and on the road while on its line; the start maneuver (off the grid on its lane, no move across the road before four stations past the line, onto its line in turn within 20 s, no contact — read from the kernel's own contact hold, CF_HIT; six circuits); a shoved rival eases back on an S-curve and keeps its speed (a straight and a bend); a rival put as far off its line as a push can leave it (up to 40 texels, four circuits, both sides) rejoins with no jump; passes on another line with no contact (the kernel's hold) and no wheel off the road, `US_PASSN` equal to the passes that got by (the slowed pole car of the GRAND FINAL); a rival held up never crawls and never gives way for more than 3 s; a race tick-for-tick the same on either console (two circuits); the baked-lines audit-2's constructions (`tests/fgt_lines_cases.py`): two rivals released level on meeting lines never grind (GRAND CIRCUIT, PINE RIDGE), a rival in a contact hold still follows the car ahead (its CF_FOL and speed through the hold), a reversed-pace grid sorts itself into its pace order in three laps (the quickest car by every car it started behind, lapping as it does alone; no contact, no wheel off the road, no long give-way or crawl), and a reversed grid with the sweep's driver in it has no contact, give-way or crawl; and (round 4's race remediation-2) the reversed-pace passing constructions — on RED MESA and GRAND CIRCUIT every rival 1.5 % quicker alone than a car it is stuck behind is by within two of that car's laps — and the let-by ones — on the GRAND FINAL and ROOKIE CUP 2 with the sweep's driver racing, only a quicker car asks, none gives up on one car twice, none lifts with the player's car just behind it |
| `test_forge_gt_round4.py` (31) | round 4: every car on the grid on the converter's slot for the last place (six SV_LAST values) and the badge's tiles saying it; the place a race ends in kept in the career and the battery and the next grid starting there; pole and mid-grid starts on six circuits, some with a rocket start (no two cars on one slot; no rival-rival contact from the kernel's hold; every rival onto its line, on the tarmac by CF_SURF and the floor, never put back, not stuck, round its lap); the rocket start's speed every tick against the driving model, inside / on the beep / on the green / before / after / twice / let go, NTSC and PAL tick for tick, and its squeal on an effect voice of the S-DSP from the cue's frame; a nailed start past the car beside within a second and two grid rows up on a plain one at two seconds (two circuits); NEON HARBOR's two events not won by the quickest car a new career brings (whole races); HARD's first event not won by the starting purse's quickest buy (its own test since tuning phase 1's remediation, A1-4) but won by an upgraded car (`xfail(strict=True)` until phase 2); each setting's field as the race resolved it against the catalogue, the catch-up switch, the easing; HARD's rescue hold and grass cap; the Dog-Leg flat out against braked; the start test also PRO TROPHY 2 on HARD from mid-grid, and the rivals' contact with the player's car asserted (10 ticks in 30 s at most) |
| `test_fgt_tools.py` (19) | (tuning phase 1 and its remediation: the class lists; every part on a list raising a level from every subset of the rest; the lap table — `tuning_laps.json` — measured at the catalogue's levels and every maxed car inside the next class's stock band on four circuits; only the S car near 15) every blob in the ROM where the allocator put it; what the stat tables mean; pose and projection tables against the geometry; the catalogue; every field what `field_design.py --design --keep-leaders` gives (no hand edits, no correction tables), and every HARD one what `--hard` gives; NEON HARBOR's leaders a lap quicker than every car a new career brings there with two parts, and HARD's first three pole cars than everything the starting purse buys (the laps file); the packs |
| `test_fgt_{cars,sky,ui,show}_convert.py`, `test_fgt_tracks.py` (170) | the art converters, from the artists |

Not covered, in the order it would be worth adding: whole races beyond the
first event (the tools scan all twelve: §5), a rival shoved by the player on
every circuit (the knock test is GRAND CIRCUIT's), sand, the results and
sting songs, most of the forty effects, sprites at the screen's left edge.

Two findings from writing them are worth keeping:

- **The PPU shows the race's state of a frame ago.** OAM and patched tiles
  are uploaded in the VBlank after the tick that computed them. Every
  state-against-picture comparison either stops the car first or reads the
  state, advances a frame, then reads the PPU.
- **The outcome tests found a model bug the tick-for-tick test could not.**
  The mirror agreed with the ROM exactly — both applied the same table — but
  "gearing raises the top speed" failed: a top speed in the upper half of a
  speed band was never reached, because the band's acceleration was sampled
  at its centre, past the top speed. Two neighbouring TOP levels drove alike.
  The generator now gives every band that begins below the top speed a floor
  of pull, and `test_fgt_tools.py` pins that each TOP level has its own top
  speed and reaches it.

---

## 7. Art and audio pipeline

Five roles worked from the art bible, each with its own converter and tests:

| role | source | converter → engine format |
|---|---|---|
| vehicles | `art/fgt/cars/` — eight Blender models (`car_models.py`), rendered at 33 angles × 7 elevations, pixelated to a 16-colour role palette | `tools/fgt/cars_convert.py` → frame files, per-tier anchors, palettes + paint ramps |
| vehicles, showroom | `art/fgt/cars/showroom/` — the same eight models rendered from the menu backdrops' camera (9° above the floor, measured from the backdrop), 33 angles, wheels held still | `tools/fgt/show_convert.py` → 64 × 48 frame files; `tools/fgt/pack.py` drops the two empty tile rows (checked) and tiles the ROM windows |
| circuits | `art/fgt/tracks/` — track definitions built as Blender scenes and rendered top-down | `tools/fgt/tracks_convert.py` → 512 × 512 tile map, ≤ 256 tiles, 80 colours, surface flags, racing line with advised speeds, minimap |
| skies | `art/fgt/sky/` — Blender skies composed into 512-px panoramas | `tools/fgt/sky_convert.py` → tiles, map, palette, three gradient planes |
| interface | `art/fgt/ui/` — title and backdrops rendered in Blender, font, panels, HUD and effect sheets drawn in code | `tools/fgt/ui_convert.py` |
| audio | `assets/fgt_audio/` — synthesised samples, eleven songs in MML, the effect list | `tad-compiler` export, checked in |

`tools/fgt/stage_assets.py` runs each converter (or a placeholder generator
in the same format if a role's art is absent), and `tools/fgt/pack.py` lays
the per-circuit and per-car files into fixed-stride blobs. No art, sample or
melody is taken from an existing game.

---

## 8. Known limits

- **Scanline sprite limit.** Exceeded in dense packs, and how often depends
  on the car. In the scripted podium race with the HALCYON C (the car the
  whole-race tests drive): 38 slivers on a line on 0.1 % of the frames, and
  not one opaque pixel in a dropped sliver — which is what those tests
  assert. With the MERIDIAN GT, which spends longer threading the pack, the
  same race is over the limit on 3.3 % of its frames (40 at most) and the
  tests' own count — which treats a partly covered sprite as wholly dropped,
  so it is an upper bound — gives 1,390 opaque pixels over 6,137 frames on
  NTSC and 17,266 on PAL (audit-4 B7). Effects are dropped first by
  construction; what is left comes off the top rows of the player's own car
  for a frame or two. In a captured frame of that race the car looks whole
  to the eye; nobody has yet looked for the flicker in play.
- **Frame budget.** On the remediated build the dearest frame found is
  the START with the player driving into the merging field (B + LEFT held
  from the green on PINE RIDGE, PAL): 293 of 312 lines (93.9 %), 3 lines
  inside the 95 % line — the five rivals leaving their lanes for their
  lines while the player's car presses into them (audit-1 found 291 on the
  rollout's build, A1-13). Whole races with the sweep's or the pack driver:
  PAL 289 of 312 (ROOKIE CUP 3, pack), NTSC 240 of 262 (WORLD GP 2, pack).
  The rivals cost less a tick than the old steering AI on average (30–33
  lines against 50); the dearest race tick is the start's merges, 105 lines
  NTSC against the old AI's 79–82 (mid-race 85). The
  probes, `test_the_dearest_mid_race_frames_fit_too` and
  `test_the_run_home_after_the_flag_fits_too` cover the start, the frames
  after a rescue, twenty seconds of WORLD GP 1 and one run home; a human
  player who drives through a pack differently could find a dearer frame. If
  one overruns, the cost is a repeated picture, not a fault.
- **The minimap is a thin line.** BG3 text tiles draw in front of every
  sprite, so the map is the racing line only, thin enough for a car's dot to
  show around it. Over GRAND CIRCUIT's grandstand it is hard to read.
- **The podium claim rests on a scripted driver.** "A clean drive in the
  stock car is a podium" is what `tools/fgt/field_sweep.py` finds (§5), and
  its driver is not a person: it brakes for the line's advised speeds, never
  dives inside, and passes by moving off the line on the side of the road
  the other car is not on. The bracket's three better drivers (later
  braking, more corner speed) are better than it by 0.15–3 % a lap, and win
  six of the twelve events; a person clearly better will find more. (Round
  2's account of the stock car's two wins — "the catch-up is the likely
  reason" — was wrong for GRAND FINAL: its pole car was never 8 waypoints
  ahead, so never eased; it was simply slower than designed. Audit-5 A5-11.)
- **No way to reset the course records.** They go only with a blank or
  older-format battery. One could be a held combination on DRIVERS, asked
  twice like an erase; not built (the brief: say, don't build).
- **No slipstream.** A rival as fast as the player down the straights cannot
  be passed there; the fields avoid the case rather than the game solving it.
- **Manual gears are bare**: no clutch, no penalty for a missed gear beyond
  the limiter or the labouring engine, and a rescue leaves the gear where it
  was (in fifth, from rest, the car is slow until the driver changes down).
- **The rivals' racing is what the bake gives them.** They follow three
  lines and two lanes (§1.2); a pass needs two lines 15 texels apart for a
  window long enough to get by in at the pace one car has over the other
  (12 cells, 384 texels, at the least), so two rivals of nearly the same
  pace — every field's neighbours, 1.5–3 % apart — follow rather than pass:
  in the 48 whole races of remediation-1 no rival was ever held behind a
  slower one, and the only changes of order between rivals were the two
  slowest swapping after the player disturbed them (PRO TROPHY 1). Held up
  behind a slower one for three seconds a rival asks to be let by (§1.2
  "Held up: let by"): measured on the GRAND FINAL's field with its pace
  swapped round (the tests' `swap` case), the field sorted itself into its
  pace order in three laps with no contact; behind the GRAND FINAL's pole
  cut to 3.0-3.5 texels a tick they pass (the pass test). STREET CUP 3's
  pole cut to 3.5 was not passed in 157 s before the let-by rule (that pole
  is slower only on the straights: audit-2 A2-7) and was not re-measured;
  a car the player puts on the grass has not been measured. A car level
  with another where their lines meet drops behind it. They do
  not defend or react to the player beside them; contact is the push-apart, a sideways shove off the
  line, eight ticks held, and a rejoin. A player who barges through the
  field (the pack driver, which never pulls out) is not slowed by it more
  than by passing cleanly: it is on the podium in all twelve, and wins STREET
  CUP 1 (§1.2: before round 4; NEON HARBOR's fields are all out now).
  HARD (§1.2 "Difficulty") is a faster field, no easing, slower run-off
  and a dearer rescue — not cleverer racing.
- **The start can hold a rival on its lane** for up to about twenty seconds
  while the strip of road its line takes is not clear (a car crossing from
  one column to the other waits for a gap). A lane is a constant offset 11
  texels from the centre, checked on the tarmac everywhere; its pace is its
  own curvature's.
- **The centre is sixteen-texel chords** (§1.2): within 0.34–0.62 texels of
  the true centre line; a chord into a checkpoint is up to 0.7 texels longer
  or shorter than the rest. A rival's speed is centre-line texels a tick: on
  the inside of a hairpin it moves up to a fifth less road than that, and
  only contact (the speeds meet) reads it as a speed. Its heading steps in
  quarter stations, finer than the sprite's 64 views.
- **The fields' margins are narrow** (§1.2, §5): the leader is 0.3–1.3 s up
  the road from the stock car at the flag (the catch-up holds a leader about
  eight waypoints ahead of a slower player; the 1.5–3 s aimed at is not
  reachable while a better driver must be able to win), and where a better
  scripted driver wins it wins by 0.15–3.6 s. On STREET CUP 3 no bracket
  driver is quicker than the sweep's at all. The margins are deterministic
  but brittle: a kernel change moves traffic, and GRAND FINAL's result moved
  by 1–3 s with each of the rollout's last three; re-run the twelve-event
  round after any change. A person will find different margins.
- **Rivals seldom pass one another.** A field's pace gaps are 1.5–3 % a lap
  and a pass must be made inside 640 texels where two lines stay apart, so
  a quicker rival behind a slower one mostly follows; the start keeps the
  grid's order (the pace order) for that reason (`fgtl_form`, the slower car
  letting a quicker one in). A rival knocked out of order by the player can
  stay out of order for a while.
- **One upload a VBlank.** At a start, when every rival changes tier within
  a few frames, a car can show the frame for its previous size for up to five
  frames.
- **After a rescue the floor catches up.** The Mode 7 map follows the camera
  at two rows and two columns a frame — enough for any speed in the game,
  not for a teleport — and after a rescue it starts two frames late and runs
  at half that pace for eight more, so that its dearest fetch does not land
  on the cars' dearest redraw (§5). A rescue that moves the car N tiles
  leaves the floor behind the camera for up to N / 2 + 6 frames. For a short
  rescue (a few tiles: most are) nothing is seen. For a long one — a car lost
  for ten seconds can be put back a thousand texels away — about half the
  visible floor is wrong for most of a second (audit-2 measured 47 frames for
  a 143-tile jump, before the half-pace start added four). The map test
  waits the bound after a rescue (`drive_leg`); the rescue test waits a
  fixed forty frames for its short jump.
- **The place badge trails the true order** while cars are level within a
  car length, for up to about two seconds; a clean pass shows in a quarter of
  a second (§3).
- **One copy of each career.** A battery write torn by a power cut loses
  that career (the other two slots are not touched by it).
- **The showroom car is small for its room**: 0.59 of the backdrop's own
  scale (the list panel leaves 42 px beside the turntable's centre). A
  smaller turntable in the backdrop would fix the proportion; the frames
  would not change.
- **The car library does not build the same mesh twice** (`carlib.ellipsoid`
  returns faces in a different order in each Blender process): re-rendering
  the race frames can move a pixel on two models. The checked-in strips are
  the build's inputs, so the ROM is unaffected; the showroom set carries its
  own fix (`det_mesh.py`).
- **Balance** is by the scripted driver, not by play-testing with people.
- **Content the game does not have**: time trial, two players, replays, an
  options screen, a pause menu (pause cannot quit a race), a paint shop for
  the player's car, an ending after the final, lap records, named rivals.
  RESULTS is a few lines of text. "Animated" models means rendered turns,
  palette-cycled wheels and brake lamps — not steering lock, roll or
  suspension travel.
