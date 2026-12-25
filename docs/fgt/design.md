# SUPERFORGE GT — design and engineering record

> **Working notes.** We wrote this for ourselves while building the game. It's long,
> and parts of it are out of date. For the short version, read
> [How it works](../how-it-works.md).

`game/forge_gt` · `make forge_gt` → `build/forge_gt.sfc` (6 MB ExHiROM, FastROM,
battery RAM) · features `engine/features/fgt_*` · tools `tools/fgt/` · art
`art/fgt/` · audio `assets/fgt_audio/` · tests `tests/test_forge_gt_*.py`,
`tests/test_fgt_*.py`.

A career racing game for the SNES, written in 65816 assembly on the
SuperForge kit. Buy a car, race eleven Mode 7 circuits against five rivals for
prize money, spend it on parts, and feel the parts in the car.

This file says what was built, why it is shaped the way it is, and what was
measured. The art contracts are in [`art_bible.md`](art_bible.md); the sound
design is in [`assets/fgt_audio/README.md`](../../assets/fgt_audio/README.md).

**Tested on real hardware.** The owner has played the game on their own 1992
US (NTSC) Super NES console and reports that it "performs great" (2026-11-22).
Everything else in this record was measured on the emulator.

---

## 1. The game

| | |
|---|---|
| Cars | eight, from a 78 hp city car to a 560 hp prototype; each modelled and rendered in Blender — once for the race (33 angles × 7 sizes, from above) and once for the showroom (33 angles from the backdrop's own low camera) |
| Circuits | eleven, one of them also run backwards, each a 4096 × 4096-texel world with its own tile set, palette, sky and racing line |
| Events | twelve — three cups of three, a two-race grand prix and a final; a podium opens the next (HARD: the top two; MAX: a win) |
| Difficulty | eleven levels per career: NORMAL, HARD, MAX, MAX 2X .. MAX 9X (§1.2 "Difficulty") |
| Parts | twenty-three, in nine kinds (engine, turbo, exhaust, gearbox, tyres, suspension, brakes, weight, aero), bought in any order from the car's class's list (eleven, nine, five or three) |
| Money | prize money by finishing place; a car sells back for 60 % of what was paid for it; three careers on battery RAM, each under its driver's initials |
| Rivals | five a race, chosen per event: a car (model, tune step, paint) and one of nine drivers, from an ace to a learner |
| Music | seventeen original songs — title, menu, results, two stings and twelve for the circuits — and forty-six sound effects, twenty of them the engine voices, six the rivals' and one the ending's fireworks (Terrific Audio Driver, forked: `vendor/tad/README.md`) |

**Controls.** Race: B throttle, Y brake, A handbrake, d-pad steers, START
pauses (on the grid too: a small menu — RESUME, RESTART RACE, EXIT TO MENU —
up / down and A, START resumes), SELECT puts the car back on the racing line; with manual gears (an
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
START goes straight to HOME on a fresh career, named DBG, with every event
unlocked and 5,000,000 CR to buy any car with — no profile is chosen or
named — and nothing is written to the battery (§3, "The code").

### 1.1 What a part does

A car is five **stat levels**, 0..15 each: ACC, TOP, GRIP, BRK, HND. The
levels select rows of generated tables (`tools/fgt/gen_game_data.py`); the
kernel computes no handling number at run time:

| stat | table | what the driver feels |
|---|---|---|
| ACC, TOP, and the car's engine and gearbox | the car's own acceleration row, built at the race's arm (int9, "Gearing" below) | the acceleration curve, its shape, and where it runs out |
| TOP | the gearbox's top speed | top speed (3.0 + 0.215 × level texels a tick; × 60 = km/h on the HUD; a close box on its own runs out of revs at 98 % of it) |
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
**Dirt** (int9; RED MESA's dry wash, the art bible's surface 7) is the
circuit, not run-off: no cap, no drag, never "off the road" to the rules,
the shortcut probe or the rivals. Its grip is its own table, 0.015 +
0.0028 x GRIP against tarmac's 0.030 + 0.0022 x GRIP (a stock PICO 13 keeps
64 % of its tarmac grip, an AEGIR LM 86 %, and each GRIP level is worth
about 1.3 times what it is on tarmac); the pull is 3/4 and the brakes 13/16
of tarmac's; and the nose may lead the tyres by 10° under steering alone,
all of it free of scrub, so the car drifts on its own (the handbrake works
as on tarmac). Dust and the gravel rumble mark it. The rivals' lines are
baked with the dirt's grip and brakes for the reference car, and on a dirt
cell a rival is paced by its own tyres' dirt scale (CF_AISPDD) and pulls
3/4 (`lines_bake.py`, `fgt_lines.asm` fgtl_pace / fgtl_tick).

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
passed by coming within the layout's reach of it (40 texels; RUNWAY 27, whose
corridor is 128 wide, 76 — §3.2 "Strict gates"). A car that cuts further than that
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
  level or two of TOP or GRIP on a class's better cars (phase 2: SPARRA RS
  TOP 1 GRIP 1, BISON V8 TOP 2, GLACIER X4 TOP 1 GRIP 2, NOVALUX S TOP 2). A
  trim never falls inside a part's whole line — every part on a trimmed
  car's list also carries a level of a stat the trim does not touch, or
  more of the trimmed stat than the trim (asserted by the generator) — so
  **every part on a list raises a level from any state, in any order, and
  the ceilings are reached only with the whole list on**
  (`tests/test_fgt_tools.py` checks every subset). And (phase 2, tuning
  audit-2 A2-2) every part raises a stat ITS KIND PROMISES from any state
  (`gen_game_data.PROMISES`: engine, turbo and exhaust ACC or TOP; gearbox
  TOP or, since int9, the gearing itself;
  tyres GRIP or BRK; suspension HND or GRIP; brakes BRK; weight ACC, BRK or
  HND; aero GRIP or HND — `check_promises`, run by the generator and by
  `test_every_part_raises_a_stat_its_kind_promises_whatever_was_fitted_before`;
  on a console, `test_a_trimmed_car_bought_to_its_ceilings_part_by_part`
  buys each trimmed car's list through the shop's pad, the trimmed parts
  last). Before it, the last part bought on a trimmed stat could add only
  BRK or HND (CLOSE RATIOS gave brakes, SPORT EXHAUST and LIGHT FLYWHEEL
  handling, WIDE WHEELS handling): now every part with TOP also carries
  ACC (SPORT EXHAUST 1/0/0/0/1, CLOSE RATIOS and LIGHT FLYWHEEL 1/1/0/0/0),
  and the tyres carry BRK (WIDE WHEELS 0/0/1/1/0, SPORT TYRES 0/0/1/2/0).
  The TURBO KIT, which shared the 2,600 CR RACE MANIFOLD's line for 6,400 CR
  (A2-7), is 2/1/0/0/0: the class-C list's most power. Two stock cars moved
  to make room for the overlap's 2 % (below): the HALCYON C 4/3/5/5/6 (was
  TOP 4: the slowest B car now opens the band upward) and the NOVALUX S
  8/9/9/8/8 (was ACC 9: with the A list's ACC its ceiling would be 13,
  past the AEGIR LM's 12).

| car | class | stock | maxed within its list = ceiling | list |
|---|---|---|---|---|
| PICO 13 | C | 2/1/3/3/5 | 10/4/5/7/9 | 11 parts |
| SPARRA RS | C | 3/2/4/4/7 | 11/4/5/8/11 (trim TOP 1, GRP 1) | 11 parts |
| HALCYON C | B | 4/3/5/5/6 | 9/7/9/9/10 | 9 parts |
| BISON V8 | B | 6/6/4/4/3 | 11/8/8/8/7 (trim TOP 2) | 9 parts |
| GLACIER X4 | B | 6/4/7/6/6 | 11/7/9/10/10 (trim TOP 1, GRP 2) | 9 parts |
| MERIDIAN GT | A | 7/7/8/7/8 | 11/10/10/9/9 | 5 parts |
| NOVALUX S | A | 8/9/9/8/8 | 12/10/11/10/9 (trim TOP 2) | 5 parts |
| AEGIR LM | S | 11/10/12/11/10 | 12/11/13/12/11 | 3 parts |

- **The overlap, on the road** (audit-1 A1-2; phase 2, tuning audit-2
  A2-1). The lists, lines and trims are set by MEASURED solo flying laps —
  `tools/fgt/solo_laps.py`: each set of five levels written into the
  player's car at the green, the rivals parked (`field_sweep.py --flying`),
  by the bracket's drivers, and each car's lap is the BEST of them (each car
  driven its own best way; on one driver the margins were thinner than the
  1.5 % the drivers spread, A2-1). `tools/fgt/tuning_laps.json` holds them
  on three circuits, each with its levels and every driver's lap
  (`test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road`
  goes red if the catalogue no longer makes those levels). SAKURA RING left
  the table with its new bus-stop (phase 2; its laps are in solo_laps.json).
  Stated rule: every car maxed within its list laps **inside the next
  class's stock band** — quicker than its slowest stock car and at least
  **2 %** slower than its quickest — and never quicker than any stock car
  two classes up; a maxed class-A car is never more than 0.5 % quicker than
  the stock AEGIR LM and quicker than every stock A car; the AEGIR LM with
  its works parts is the quickest car in the game. Measured margins (on the
  quickest stock car of the next class): class C maxed +3.4 to +8.2 %, class
  B maxed +2.1 % (the HALCYON C on PINE RIDGE, the tightest) to +7.0 %; class
  A maxed against the stock AEGIR LM −0.3 % (the NOVALUX S on RED MESA) to
  +3.0 %. Flying laps, seconds, the best driver in brackets:

| car | SUNSET BAY stock / maxed | PINE RIDGE stock / maxed | RED MESA stock / maxed |
|---|---|---|---|
| PICO 13 | 54.35 (late3) / 46.42 (late) | 71.47 (brake) / 64.28 (sweep) | 53.08 (late) / 44.33 (late) |
| SPARRA RS | 51.18 (late) / 46.32 (late) | 68.78 (sweep) / 64.75 (sweep) | 49.93 (late) / 44.27 (late) |
| HALCYON C | 48.68 (late) / 41.27 (late3) | 66.02 (sweep) / 56.23 (brake) | 47.07 (late) / 38.43 (late) |
| BISON V8 | 44.78 (late3) / 40.62 (late3) | 62.35 (sweep) / 56.62 (sweep) | 40.98 (late3) / 37.08 (late3) |
| GLACIER X4 | 46.12 (late3) / 41.12 (late3) | 61.87 (brake) / 56.42 (sweep) | 44.42 (late) / 38.30 (late) |
| MERIDIAN GT | 42.18 (late3) / 38.08 (late) | 57.43 (brake) / 53.23 (brake) | 38.65 (late) / 34.28 (late) |
| NOVALUX S | 39.60 (late3) / 37.27 (late) | 55.07 (brake) / 52.43 (brake) | 35.93 (late3) / 34.03 (late) |
| AEGIR LM | 36.97 (late) / 36.18 (late3) | 51.70 (brake) / 50.68 (sweep) | 34.13 (late3) / 33.02 (late3) |

  What the drivers measure: on these circuits TOP is worth 2–5 % of a lap a
  level, GRIP 0.4–1.3 % (SUNSET BAY, PINE RIDGE) or ~0.2 % (the fast RED
  MESA), ACC ~0.25 %, BRK and HND next to nothing for a careful driver — and
  the drivers differ by circuit: on SUNSET BAY late3 or late is always the
  quickest, on PINE RIDGE sweep or brake (late and late3 leave the road in
  the esses), on RED MESA all four are within 0.5 % (solo_laps.py
  CIRCUIT_DRIVERS: the drivers measured on each).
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
  (tested by patching the ceilings in the console's ROM memory). A rival
  is held to the same ceilings (phase 2; the menu's event start, `mn_caps`):
  stock + its tune step on every stat, clamped at its car's ceiling — before,
  only at 15, so HARD's last fields outran a maxed AEGIR LM.
- The grip, steering and braking tables are unchanged: the levels still
  select the rows. The acceleration is the car's own (below).

**Gearing** (int9; the owner: *"For tuning, parts that should affect how the
car is geared should actually affect how the car is geared and the
acceleration curve. I don't know if we actually did that or just changed one
overall parameter."* — it was two parameters: ACC scaled one curve,
`accel0 × (1 − (v/vmax)²)`, the same shape for every car, and TOP stretched
it; both gearbox parts were +1 ACC +1 TOP like any engine part, and the
HUD's gear came from fixed 64ths of the top speed and drove nothing but the
HUD and the note: the research record, `gt_track_ideas.md` §4).

- **The model** (`tools/fgt/gearing.py`). Each car has an ENGINE CHARACTER —
  its torque against revs, one of four 17-point shape tables (FLAT, a lazy
  V8: the BISON V8; MID, an ordinary four: SPARRA RS, HALCYON C; PEAKY,
  little low down and everything at the top: PICO 13, MERIDIAN GT, AEGIR LM;
  TURBO, lag then a plateau: GLACIER X4, NOVALUX S) — and a FIVE-SPEED
  GEARBOX: where each gear runs out of revs, as a share of the top speed
  (fifth just past it, so a stock car is held by drag), how heavy the
  rotating parts are (a heavy flywheel eats pull in the low gears, where the
  engine spins fastest against the wheels) and how many ticks a change
  takes. In each of 32 speed bands of 15 km/h the generator works out the
  gear the automatic box is in (it changes up at the band edge where the
  next gear pulls harder, never past a redline) and the pull there: the
  engine's torque at that gear's revs × the gear's ratio ÷ its rotating
  mass, less drag, integrated over the band; the band a change lands in
  also pays the change's lost time. That is a car's **G row** — the pull in
  128ths of its ACC level's accel0 — per car, gearbox state, final drive
  and TOP level (`gen_game_data.py` packs them: a combo record of 76 bytes,
  G, the four shift bands, each gear's redline speed, the top speed and the
  tune shop's sprint times; `GPTR` points a (car, slot, final, TOP) at its
  record). ACC is still power to weight: it scales the row. TOP is still
  gearing and drag: it is where the row runs out.
- **The stock fit.** Each car's thrust scale and drag share (`GEARBOX` P,
  dk) are fitted (`gearing.py fit`) so its stock laps on all six circuits
  are the old curve's, on a proxy (a `lines_model` follower on the line at
  the car's grip pace; it ranked a curve's lap within ~0.2 % of the
  console's), then MEASURED: the stock-lap table below. A geared curve
  fitted to 0–80 % time would have lapped 0.25–1.3 s slower (the research);
  fitted to the lap, it launches harder and steps at each change instead.
- **At the race's arm** (`fgt_race.asm fgtr_stats`, far code): each car's
  row is accel0 × G >> 7 for each of its 32 bands (two 8-bit multiplies a
  band; the two launch bands, under 30 km/h, capped by traction at 0.022 as
  before) into its 64 bytes of `US_ACCROW`; its top speed is its record's.
  For the player's car the arm also writes the gear in each band
  (`US_PGEAR`) and each gear's redline (`US_PDIV`).
- **Per tick.** `fgtr_car`'s speed band is a quarter texel now (grip and
  steering are held over two of them: their tables duplicate each value, so
  they drive exactly as before); the pull is `US_ACCROW` at the car's offset
  and band — an absolute read where the old one was long, a cycle cheaper.
  The rivals pull by their own rows (their own engines and stock gearboxes,
  at their tuned levels: `lines_model.py` reads the same rows).
- **The gear, the needle and the note** (`fgtr_engine`): the gear is the
  player's car's `US_PGEAR` for its band; the revs are the speed as 64ths of
  that gear's redline (one divide, as before), through `fgtr_rev_n` to the
  rev step — so the needle climbs through each gear and falls at each
  upshift by as much as that car's ratios say, and the engine note (which
  plays the rev step) follows. The one rival heard keeps a generic map
  (`fgtr_rev_tab`): only the player's car keeps a gear table at run time.
- **The gearbox parts** reshape the gearing instead of adding the generic
  +1 ACC (each keeps its +1 TOP: a lap is mostly top speed — a TOP level is
  1–5 % of a lap, an ACC level 0.1–0.6 % on the proxy, and without it every
  ceiling build would lap 1–5 % slower):
  - **CLOSE RATIOS** (class C): the four lower gears closed up toward fifth
    (their redlines' spread compressed, `CLOSE_EXP` 0.70) — a taller first
    (a softer launch), smaller steps and the engine nearer its peak through
    the middle of the range. Its fifth is geared for more power: on its own
    (the car's TOP at most its stock + the box's own level) the engine runs
    out of revs at 98 % of the top speed (`CLOSE_TOP`: 4 km/h on a PICO 13);
    paired with another part that raises TOP (TURBO KIT, RACE MANIFOLD) it
    pulls all the way.
  - **LIGHT FLYWHEEL** (classes B and A): the engine revs quicker — 40 % of
    the rotating mass (`FLY_J`: about +25 % pull in first, +10 % in second)
    and changes in half the time (`FLY_TS`).
  - The kind's promise (`PROMISES`, `check_promises`) is now TOP or the
    gearing itself (`gear_slot`: a gearbox part always changes it), and the
    shop's NO GAIN guard counts a gearbox change as a gain (`shop_gain`,
    `US_MGB` against `US_LVGB`). A car's ceilings lose the gearbox part's
    ACC level (C: PICO 13 9/4/5/7/9, SPARRA RS 10/4/5/8/11; B and A one ACC
    less each); the ceiling builds' laps are in the table below.
- **The tune shop** shows it on the detail strip's free row: `0-160 3.91→3.36`
  — the seconds from rest to 160 km/h (100 mph with the mph option) on
  the throttle alone, the car as it is and, green after an arrow, as the part
  on offer would make it when that differs. The arrow is one font cell (glyph
  126, drawn as an arrow: `MT_ARROW`), so the new time ends one blank column
  short of the BRK label; PWR and WT mark their after-figures with the same
  arrow in the same column (`md_accel_far`; the times are
  the generator's, per record and ACC level, `sprint_ticks`, the kernel's
  own arithmetic). Every part that touches the engine or the gearing moves
  it — the gearbox parts, which move no ACC bar, included.
- **The grid** carries the gearing to the race: `GR_GEAR` (the model word's
  high byte) — bit 0 the gearbox slot (`mn_mask_levels` sets `US_LVGB` for a
  gearbox part the car's class takes), bits 1–2 the final drive.
- **The final drive** (int9 milestone 2: a SETTING, not a part — a part
  that traded top speed for pull would break the owner's rule that no part
  takes a level away, tuning phase 1). SHORT / STANDARD / LONG, per car, in
  the tune shop: left shorter, right longer (`shop_lr`), free, at once,
  shown on the row FINAL (`< STD >`, the arrows where it can still move)
  and in the acceleration line, which is worked out for the car's setting.
  SHORT multiplies the pull at every speed by 1.12 and puts every gear's
  redline, the top speed with them, at 0.99; LONG 0.88 and 1.01
  (`gearing.py FINAL_PULL`, `FINAL_TOP`). A lap is mostly top speed, so the
  top-speed side is kept to a percent and the pull side made large: sized
  on the proxy so SHORT wins the street circuits (NEON HARBOR, GRAND
  CIRCUIT) and LONG the fast ones (RED MESA, SAKURA RING, SUNSET BAY) by a
  few tenths, and no setting is quickest everywhere for any car, stock or
  at its ceiling; measured below (`test_no_final_drive_is_quickest_on_every_circuit`).
  Stored two bits a car in the career's spare byte 66 (`SV_FINAL`: slot k
  at bits 2k..2k+1, 0 STANDARD) — a zeroed byte is every car STANDARD, so
  no save-format bump; a car bought into a slot starts STANDARD (the dealer
  clears its bits). The race reads it through `GR_GEAR` bits 1..2; `GPTR`
  has a combo per final drive (the stats blob grew to 15.6 KB, its claim
  to 16 KB). Measured, solo flying laps against STANDARD (the stock-fit
  table's drivers):

| build | SUNSET BAY | PINE RIDGE | NEON HARBOR | RED MESA | SAKURA RING | GRAND CIRCUIT |
|---|---|---|---|---|---|---|
| PICO 13 stock, SHORT | +0.75 % | +0.04 % | **−0.60 %** | +0.66 % | +0.60 % | **−0.22 %** |
| PICO 13 stock, LONG | **−0.72 %** | +0.07 % | +0.85 % | **−0.57 %** | **−0.54 %** | +0.54 % |
| MERIDIAN GT stock, SHORT | +0.79 % | **−0.35 %** | **−0.86 %** | +0.44 % | +0.61 % | +0.46 % |
| MERIDIAN GT stock, LONG | **−0.48 %** | −0.05 % | −0.03 % | **−0.72 %** | **−0.62 %** | −0.13 % |

  Each setting is the quickest somewhere and none everywhere: SHORT on
  the street circuits (and PINE RIDGE for the stronger car), LONG on the
  fast ones; the PICO 13 is quickest STANDARD on PINE RIDGE.
- **Measured** (int9, `tools/fgt/solo_laps.json`: solo flying laps,
  `field_sweep.py --flying`, keys `A/T/G/B/H@MODEL.SLOT`; before = the
  pre-int9 ROM's, keys of levels alone). One bracket driver a circuit —
  SUNSET BAY late3, PINE RIDGE sweep, NEON HARBOR late, RED MESA late,
  SAKURA RING late, GRAND CIRCUIT sweep — and on RED MESA and where a cell
  moved most, the rest of the bracket; a cell is the best of the drivers
  measured both times. **The stock fit**, seconds and change:

| car | SUNSET BAY | PINE RIDGE | NEON HARBOR | RED MESA | SAKURA RING | GRAND CIRCUIT |
|---|---|---|---|---|---|---|
| PICO 13 | 54.35 → 54.37 (+0.04) | 71.95 → 72.10 (+0.21) | 80.58 → 80.40 (−0.22) | 53.08 → 53.08 (0.00) | 50.07 → 50.10 (+0.06) | 82.85 → 82.85 (0.00) |
| SPARRA RS | 51.37 → 51.28 (−0.18) | 68.78 → 68.90 (+0.17) | 77.08 → 77.28 (+0.26) | 49.93 → 49.97 (+0.08) | 47.17 → 47.13 (−0.08) | 79.20 → 79.32 (+0.15) |
| HALCYON C | 48.75 → 48.68 (−0.14) | 66.02 → 66.03 (+0.02) | 73.25 → 73.47 (+0.30) | 47.07 → 47.05 (−0.04) | 44.50 → 44.45 (−0.11) | 77.68 → 78.03 (+0.45) |
| BISON V8 | 44.78 → 44.77 (−0.02) | 62.35 → 62.37 (+0.03) | 68.63 → 68.85 (+0.32) | 40.98 → 40.97 (−0.02) | 38.80 → 38.78 (−0.05) | 71.53 → 71.65 (+0.17) |
| GLACIER X4 | 46.12 → 46.07 (−0.11) | 62.33 → 62.42 (+0.14) | 68.93 → 68.98 (+0.07) | 44.42 → 44.42 (0.00) | 42.03 → 42.00 (−0.07) | 72.63 → 72.90 (+0.37) |
| MERIDIAN GT | 42.18 → 41.90 (−0.66) | 57.87 → 57.93 (+0.10) | 63.83 → 63.90 (+0.11) | 38.65 → 38.68 (+0.08) | 36.80 → 36.83 (+0.08) | 66.95 → 66.97 (+0.03) |
| NOVALUX S | 39.60 → 39.67 (+0.18) | 55.48 → 55.62 (+0.25) | 60.87 → 61.10 (+0.38) | 35.93 → 35.77 (−0.45) | 34.00 → 33.97 (−0.09) | 63.92 → 64.07 (+0.23) |
| AEGIR LM | 37.42 → 37.42 (0.00) | 52.08 → 52.08 (0.00) | 57.12 → 57.27 (+0.26) | 34.13 → 34.13 (0.00) | 32.35 → 32.32 (−0.09) | 59.75 → 59.87 (+0.20) |

  Every car's mean change over the six is within ±0.12 %; 42 of the 48
  cells are within ±0.3 %. The six outside: the street circuits run a
  little slow (NEON HARBOR +0.32 / +0.38, GRAND CIRCUIT +0.37 / +0.45 — the
  geared curve's softer mid-range out of their slow corners; the proxy
  ranked them within 0.2 %), and two are the drivers' own noise: the
  MERIDIAN GT on SUNSET BAY is −0.66 % by late3 and +0.46 % by late on the
  same two ROMs, the NOVALUX S on RED MESA −0.45 % by late (late3: 0.00).
  `test_each_stock_car_laps_as_it_did_before_int9` holds the mean to
  ±0.15 % and a cell to ±0.7 % — (int17, int16 audit-1 A1-5) on the
  circuits whose floor is the same under both keys: each key carries the
  floor hash it was measured on (`solo_laps.json` "floors",
  `solo_laps.floor_hash`: the map, flags and path blobs), and a circuit
  whose floor has moved since this table (NEON HARBOR and SUNSET BAY in
  int11, GRAND CIRCUIT in int12 / int14) is skipped with the reason
  printed; at least three circuits a car (today PINE RIDGE, RED MESA and
  SAKURA RING).
- **What it costs** (the profiling build's stamps, 2,400 frames each of
  vblank_probe's three events and its scripted driver, before → after): the
  race tick with sound, mean 67.5 / 65.9 / 68.0 → 66.9 / 65.9 / 68.6 lines;
  the player's car's own step 10.1 → 10.0–10.1 lines — no change the
  stamps can see (the row read is a cycle cheaper, the gear and revs a
  table and the same one divide as before). The arm builds the rows once:
  the race's setup frame (`frame_scan.py --setup`, six circuits) worst 106 /
  108 → 128–161 of 262 lines (~16,000 cycles for six rows of 32 bands, two
  multiplies a band), the screen still dark, none dropped. ROM0 2,365 →
  2,131 B free (the shop's line, the gear and rev code; milestone 2's left /
  right), FARCODE 26,246 → 25,588 B free; the stats blob 9,312 → 15,568 B
  (claim 16 KB).
- **The rivals**: they pull by their own rows (`lines_model` reads the same
  ones: `field_design.Tables.car` → `gen_game_data.accel_row`). The baked
  lines do not read acceleration (no re-bake). Every rival's parked laps
  (`field_sweep.py --parked 3`, ROOKIE CUP 3 and WORLD GP 1) against
  `lines_model`'s: within 0.01–0.06 s (the usual 0.07).
- **The class races** (one race each, `field_sweep.py --laps`, the class car
  stock with the sweep's driver and at its ceiling with the circuit's
  driver; before → after): ROOKIE CUP 2 stock 2nd, leader +5.92 → +5.98 s,
  ceiling won by 1.70 → 3.32 s; STREET CUP 2 stock 4th with a rescue (a
  messy run of the old build's) → 2nd, leader +1.65 s, ceiling field not
  home both; WORLD GP 1 stock 2nd, leader +1.40 → +1.37 s, ceiling won by
  4.32 → 4.25 s. No §7 outcome (docs/audit/forge_gt-phase2-balance.md) flips.
- **The ceilings and the +2 builds** (the class cars; the ceiling builds
  lose the gearbox part's ACC level and gain its reshape; the +2 builds are
  the same levels, the curve's shape alone): the ceilings move −0.3 to
  +0.8 % (one cell +1.2 %: the MERIDIAN GT on GRAND CIRCUIT), the +2 builds
  −1.0 to +0.7 %; the BISON V8's ceiling on RED MESA −1.9 % is the late
  driver's old lap (38.90; its bracket best then was 37.08). The record's
  table: the int9 report. The class overlap on the three tuning circuits
  is unchanged in kind: every maxed C car inside the stock B band, every
  maxed B car inside the stock A band (on PINE RIDGE the HALCYON C and
  BISON V8 are 1.8 / 1.9 % on the quickest stock A car by sweep, under the
  2 % margin; GLACIER X4 was the one under it before), a maxed A car within
  0.5 % of the stock AEGIR LM on RED MESA. `tuning_laps.json` (every
  bracket driver, every car) is NOT re-measured: the balance pass that
  follows owns it, and `test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road`
  stays red until then, as do the fields' designer checks (its input laps
  are keyed by car now, and the fields are being re-designed).

**Manual gears** (an option, kept with the career). The gear is the
player's — R up, L down — and the car's own box (`US_PGEAR`) is only what
the speed would like: past the held gear's REDLINE (its own, from the
car's gearbox) the engine is on its limiter and pulls nothing; in a higher
gear than the box's it labours, its pull halved for each gear too many
(twice at most); a lower gear under its redline pulls as the box's gear
does — the box's own row, its changes' steps included — never more. So a
manual box can match a well-driven automatic and never beat it
(`test_manual_gears_can_match_the_automatic_never_beat_it`). The rev needle
and the note follow the held gear's real revs. A press is one gear on
either console (§4).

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
| WS | waypoint | the station where a follower reaches it (the layout's reach before it — 40 texels, 76 on RUNWAY 27 — as the player's waypoint box does) |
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

**The player's car, stopped: gone round** (the stopped-player pass; the
owner: "Regarding stopped players, that's a bug. We have passing patterns,
use them."). With the player's car stopped on the road — parked, spun,
across it — the rivals behind it queued at 0 and never finished (the
rubber-band pass's tail test: three of ROOKIE CUP 2's rivals behind it on
the grid). The cause was the pass on it, not the seeing of it: the rival
followed it to two stations behind at its speed, 0; the let-by's rule there
(patience, then a passing window from where it stood) began a change of
line on the FIRM curve — 256 texels of the car's own travel for 16 across —
from two stations behind; a maneuver runs on travel, the car still followed
the stopped car in the strip it was leaving (its across had not moved), so
it never moved and the move never ran; and the cars behind it followed it,
at 0. Now a player's car SLOW beside a rival on its line — under a quarter
of that rival's pace (`fgtl_pslow`: stopped, spun, crawling) — is:

- *closed on to four stations* (`FGT_LN_RSTOP`; two as before for any car
  quicker), room to go round;
- *gone round at once* (`fgtl_round`, no patience, no window: a stopped
  car is no race): onto another line or lane, on the rival's own side of
  it (either side when straight behind it), whose offset at the player's
  car is `FGT_LN_SEP` (14 texels) from it — 18 if that car is rolling
  (`FGT_LN_RMARG`, from 1/8 texel a tick: a car crawling along NEON
  HARBOR's INSIDE line through the S before the split drifted 2 texels
  across into the way round, and the rival behind it followed it at its
  crawl for 23 s) — the line itself, or held up to
  six texels off it toward that side (the bake's road margin of every line
  and lane), or up to 24 where the floor itself is road there and 5 texels
  either side, at the rival's station and the player's (`fgtl_froad`, the
  world in ROM: NEON HARBOR's split branch is one line and a lane at its
  edge) — its strip clear of every rival from three behind to five ahead
  (`fgtl_clear`). Not across a split's island (`fgtl_xok`). The move is a
  swerve on the line change's own S-curve, 64 texels long (32 from under
  56 texels behind; nearer than 36, none: it waits), ending at that offset
  (`fgtl_maneuver`: the size less the offset, the offset added on), short
  enough to be 14 texels across before the two boxes could meet along;
- *held there beside it* (`fgtl_rhold`), looking for the player's car in
  the strip it goes to, not the one it left (`fgtl_rway`), until four
  stations by; then home as any pass goes home (counted in `US_PASSN`).
- (int22, the int21 audit-1 A1-1: on ROOKIE CUP 1 a car DRIVEN to a stop
  near MIDDLE had the field queue behind it for minutes) *from nearer, a
  16-texel swerve* (PS_RTINY) from `FGT_LN_RTINY` (19.5 texels) less half
  of how far across of it the rival already is (21 straight behind); *the
  queue is no car in the way* (`fgtl_clearr`: a car a station or more
  behind under 2 texels a tick, or one ahead going round it too, is not
  counted); *a rival busy with a move or a pass* that the stopped car holds
  goes round it (`fgtl_rbusy`), and one already going round that finds it
  in the strip it goes to chooses again (a lane too); *the other side*,
  crossing behind it, when its own side has no room (64-texel swerve from
  60 texels, 32 from 36, 16 from 24); the way round's offset rounded away
  from the car; *home by the merge's window* (two stations either way)
  once by it. Every tier's distance is checked in Python against the boxes
  on every heading (`test_forge_gt_stopped.py`).

The way round is cold (a rival meets a stopped player's car seldom), so its
body — `fgtl_round_far`, `fgtl_froad`, `fgtl_fsurf` — is far code, entered
by `jsl` and back into `$80` through ten thunks (`fgtl_*_l`): in `$80` it
first cost 927 B and left the FGT_PROFILE build 147 B free, under
rom0-check's margin. ROM0 now 443 B dearer (1,027 B free; FGT_PROFILE 637),
FARCODE 568 B (18,964 B free).

A player's car at a quarter of a rival's pace or more is passed by the
let-by's rule as before (0.6: above). Measured (`tests/fgt_lines_cases.py
pstop`, `tests/test_forge_gt_stopped.py`): ROOKIE CUP 2 and STREET CUP 1,
the player's car stopped on the racing line half-way down the longest
straight (NEON HARBOR: in the split's branch), at the tightest bend's apex,
across the road there, and crawling at a tenth of the quickest rival's pace
— every rival by within the test's 20 s every time it comes round (14.4 s
at the most: two rivals reaching the crawling car together in NEON
HARBOR's S take turns; the record: the paper cuts, "stopped player"), never a tick of contact, never
a wheel off the road, every rival home. (int22: 5.3 s at the most over
those eight and five driven cases on ROOKIE CUP 1 and 3 — the NEON crawl
3.4 s, its queue gone with the merge's window; the bound 12 s, 16 s the
crawl.)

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

**The rubber band, one way only** (the rubber-band pass; the owner: "add
some rubber-banding that's common for this era so that one wrong move
doesn't cost the race to where you're driving dead for the next lap and a
half"). A rival ahead of the player has its pace eased by how far ahead it
is: the gap in waypoints of the racing line (about 48 texels each), laps
included, in bands of two waypoints (`RB_SHIFT`), each band's easing a byte
of 256ths of the pace from a small table per difficulty
(`gen_game_data.py RUBBER_BAND`, in the `fgt_stats` blob at `FGT_OFF_RB`;
the race's row in `US_RBTAB`), the last band held (the cap) — worked out
once a station with the pace (`fgtl_pace`: two byte multiplies, about 100
cycles a station a rival). The first band (a rival level with the player
or a waypoint ahead) is never eased, so close racing is the cars' own pace
and a slower build is not pulled past a leader: the band only holds a
leader within reach. Nobody behind the player is ever sped up (an option
the record weighed and left out: §7 "rubber-band"), the player's car is
never boosted, and a leader the player closes on stops easing. Rivals do
not buy parts as the career goes on: an event's field is fixed, so money
spent on the car is always felt. NORMAL has the strongest row, HARD a
milder one, MAX none.

**Difficulty: NORMAL / HARD** (round 4; the owner: "a hard mode that will
definitely try your patience"). An option kept with the career (OPTIONS,
LEVEL; `OPT_HARD` in the options byte — and since the max modes the level
byte `SV_LEVEL`, below). NORMAL is the game as it was. HARD is five things,
none of them a run-time cost beyond a test:

- **A faster field.** Each event has a HARD field of its own
  (`gen_game_data.py HARD_FIELDS`, the same five slots and paints, designed
  by `tools/fgt/field_design.py --design --hard`; phase 2). The owner's HARD
  rules: the starting purse cannot win the early events; each event is
  winnable after the earnings a player would plausibly have by then; the
  GRAND FINAL is winnable by the best car at its ceiling. The earnings are a
  model (`tools/fgt/builds.py career`): the purse, then before each event
  six replays of it finished second (its second prize each), the quickest
  build the money then buys — more parts for the car it has, or that car
  sold to the dealer (its parts lost) for another — and the event won (its
  first prize). It runs SPARRA RS (three parts at ROOKIE CUP 1, the whole
  list by ROOKIE CUP 3), BISON V8 (STREET CUP 1 to PRO TROPHY 1), MERIDIAN
  GT, NOVALUX S (WORLD GP 1 and 2: HARD's money has no AEGIR LM before the
  GRAND FINAL) and the AEGIR LM at its ceiling for the GRAND FINAL — the
  best car at its ceiling, as the owner asked. The pole car is placed so
  that build, by its quickest bracket driver, wins by HARD_WIN at the
  flag with the race's start cost in (`START_COST`), and on the first three
  events the purse's build (`builds.purse`: the SPARRA RS + WIDE WHEELS)
  is 1.5 % a lap slower than it; cars 1..4 at HARD_TARGETS of the stock
  car's sweep lap (four of the five quicker than it: the stock car is off
  the podium), car 1 behind a car 2.5 % slower than itself and car 3
  likewise, so they pass. Rivals are held to their cars' ceilings (the
  tune steps 0..5 stop there).
- **A milder rubber band.** HARD's row of the table (`RUBBER_BAND["HARD"]`):
  less easing in every band and a lower cap than NORMAL's (until the
  rubber-band pass nobody was eased on HARD at all).
- **Run-off that bites.** The player's car is held to 96 km/h on grass and
  60 on sand (132 and 84 on NORMAL).
- **A rescue that costs.** After a rescue (SELECT or the automatic one) the
  car is held at rest for a second (`FGT_HARD_HOLD`) before the throttle
  works.
- **(max modes) Top two.** On HARD a top-2 place opens the next event (a
  podium on NORMAL).

**Difficulty: MAX, MAX 2X .. MAX 9X** (the max modes; the owner: "put in a
Max mode. You must finish 1st to unlock the next race. Reduce winning
payouts by 10%, rounding up to the nearest 100, and increase costs of
everything by 10%. Increase all rival speeds by 10%. Don't do a balance
pass on this ... add Max 2X through 9X. At each interval, that 10% becomes
10% more. At a certain point it should become impossible to progress
further, and that's by design"). Eleven levels in all, kept with the
career and changed between races on OPTIONS (left / right one level, A
one up and round; HOME and EVENTS show LEVEL and its name): NORMAL, HARD,
MAX, MAX 2X .. MAX 9X. MAX nX is level n + 1 and p = n × 10 % (MAX:
10 %, MAX 9X: 90 %; linear, not compounding — `forge_gt.inc` FGT_LV_*).
Every MAX level is HARD — its fields, its run-off caps, its
rescue hold (all read through `OPT_HARD`, which stays set from HARD up) —
and on top of it:

- **(rubber-band pass) No rubber band.** Pure challenge: no rival is eased
  however far ahead (`US_NOCATCH` bit 1, set at the arm from `US_LEVEL`).

- **(int16) Opened by the GRAND FINAL.** The owner: "Max and the next
  difficulties after that need to be unlocked by winning the last race on
  the previous difficulty. Otherwise they do not appear in the options
  menu." NORMAL and HARD are always open; MAX opens with the GRAND FINAL
  won on HARD, MAX 2X with it won on MAX, … MAX 9X with it won on MAX 8X.
  Per career, and no byte of its own: the ending's CHAMPION mark
  (`SV_CHAMP`, byte 71: the highest level the final was won at + 1, never
  lowered — §3 "The ending") is exactly it, the top open level being
  max(1, `SV_CHAMP`) held at MAX 9X (`fgt_level.asm` fgt_level_top_far).
  OPTIONS' LEVEL steps through the open levels only (right refused past the
  top, A round from the top to NORMAL); a locked level is never shown, and
  HOME and EVENTS show the current level, which is always open: the level
  read (`fgt_level_far`) is held to the top, and a career read from the
  battery with `SV_LEVEL` above it (a preview ROM's) has the byte held down
  in work RAM (`fgt_level_clamp_far`, from `fgsv_read`; saved with the next
  change). A DEBUG session has every level open, in work RAM only. A win
  that opens a level says so on the ending's title card ("MAX UNLOCKED!",
  "MAX 4X UNLOCKED!").

- **Only a win opens the next event** (`fgt_level.asm` fgt_unlock_far),
  and **(int17) each MAX level is a fresh climb from ROOKIE CUP 1** — the
  owner's choice on int16 audit-1 A1-1 (option B: shared progress made the
  rule unreachable, since a career reaches MAX only with all twelve events
  open). NORMAL and HARD keep the career's shared progress (`SV_PROG`),
  unchanged. On a MAX level the events open are (`fgt_prog_far`, read by
  EVENTS' list, its LOCKED line and its A, and by RESULTS):
  - **every event on a level already won** (`SV_CHAMP` above it: its GRAND
    FINAL won, which is what opened the level above);
  - **on the top open level, its run's**: `SV_MRUN`, the save block's byte
    67 (spare until then, inside the checksum), the newest event open in
    the low nibble and the level the run belongs to in the high one. A run
    that is not the top open level's reads as 0 — ROOKIE CUP 1 alone — so a
    zeroed byte, every career saved before int17, is right: no format bump.
  A win in the run's newest event opens the next one there
  (`fgt_prog_set_far`: level << 4 | event); HARD's progress is not touched.
  The top level's GRAND FINAL won opens the next level (the mark, "MAX nX
  UNLOCKED!") and RESULTS then makes the run that level's at ROOKIE CUP 1
  (`fgt_run_norm_far`, after `fgen_win_far`, before the save); HARD's final
  won opens MAX the same way. MAX 9X opens nothing, and its run stays where
  it is (the level, won, has every event anyway). The load clamp
  (`fgt_level_clamp_far`) makes the byte the top open level's in work RAM
  (saved with the next change). A DEBUG session has every event open at
  every level, in work RAM only. Tests: `test_forge_gt_max_modes.py`
  (the rule on the run, the climb across a power cycle with HARD left
  alone, an int16 career loading its run at ROOKIE CUP 1 with no battery
  write, DEBUG) and `test_forge_gt_ending.py` (HARD's win starts MAX's
  climb; MAX's win opens MAX 2X at ROOKIE CUP 1 and leaves MAX open).
- **Prizes × (1 − p), prices × (1 + p)**, each rounded UP to the next
  100 CR: every paid place, every car and every part (nothing else in the
  game charges credits). Worked on the console in BCD (`fgt_money_far`:
  the amount added 10 ± n times, then ceil(÷ 1,000) × 100), so the menus
  show the level's own amounts and pay them; NORMAL and HARD read the
  catalogue's. Resale stays 60 % of what was PAID: each garage car keeps
  the level it was bought at (`SVC_LEVEL`, the record's spare byte 5), so
  switching level does not change a car's resale (`fgt_sale_far`). The
  formulas, for tests and tools: `gen_game_data.py` level_cost,
  level_prize, sale_price.
- **Rivals × (1 + p)**: each rival is the same car and driver at (1 + p)
  times the speed everywhere on its line (`engine/features/fgt_race/
  fgt_maxlv.asm`, at the arm only): its corner paces (CF_AISPD, CF_AISPDD)
  and top speed (CF_VMAX, so its driver's share of it, CF_AITOP) × (1 + p);
  its pull × (1 + p)² with its acceleration row stretched (band b takes
  the stock row's pull at its speed ÷ (1 + p): `US_LVSRC`), so it reaches
  that top speed; and the followers' braking to their line's pace
  (`US_LNDEC`, FGT_LN_DECEL × (1 + p)²) — what the same line at (1 + p)
  times the speed needs. The baked lines, the pace codes and the rival
  kernel's rules are untouched: these are the numbers they read. Each
  × (1 + p) is x + ⌊x·n / 10⌋.

The engine's limits, held, not exceeded (the clamps):

- a rival's top speed (CF_VMAX, and so CF_AITOP) is held at 2,047 (8.8),
  just under 8 texels a tick: a follower runs under a station a tick and
  its speed band under FGT_BANDS ("a tick is under 2048", `fgtl_tick`).
  Of the 60 rivals of the twelve HARD fields it holds 2 on MAX 5X (an
  AEGIR LM at its ceiling, 1,373 × 1.5), 20 on MAX 6X, 31, 37 and 40 on
  MAX 7X, 8X and 9X (every rival of PRO TROPHY 3 there), none below;
- the corner paces are bytes (the 8 × 8 multiplier's operand), held at
  255 as they always were: 4 of the 60 reach it, all on MAX 9X.
  (Counted with the arithmetic of `tests/test_forge_gt_max_modes.py`
  `rival_on` over every HARD field.)

**What OPTIONS says of a level: its name, nothing more** (the
stopped-player pass; the owner: "I think we can drop the descriptive text
from the different difficulty settings. It's obvious to a human player that
to progress you up the difficulty, and that has gameplay effects. We don't
need to detail what those are."). The LEVEL row reads LEVEL and the level's
name; its detail strip is the controls alone (LEFT / RIGHT: CHOOSE, A:
CHANGE B: BACK, as on the SPEED and GEARS rows), its three text rows blank.
Until then each level had three rows of it (NORMAL "THE GAME AS IT WAS
MADE", HARD its rivals, rescues and run-off, MAX nX its per cents and NEW
CLIMB), with `LV_HELD_N` holding "RIVALS UP TO" to the first level with a
rival held; the strings, their drawing code and the constant are gone
(370 bytes, 364 of them in the far code bank).
`test_options_names_each_level_and_describes_none` reads the page at all
eleven levels.

The player's own car is never scaled, and the map streamer follows the
player's car only, so its per-frame limit is not reached by a rival's
speed. Rivals that fast can run wide or touch walls; they recover through
the existing rescue logic, and the race finishes (`tests/
test_forge_gt_max_modes.py`, a whole race at MAX 9X: PRO TROPHY 1, four
laps, every rival home, two of them held at the limit; §5).

From MAX 9X's numbers: the cheapest car (PICO 13) costs 12,400 CR, more
than a new career's 12,000 — a career that wants a first car there must
buy it on a lower level first. By design: past some level progress is
impossible (the owner), and nobody looked for where.

The level is `SV_LEVEL` (byte 52 of the save block, spare until then and
zero in every career saved before it): a career with 0 there reads its
level from `OPT_HARD` — an old HARD career is HARD — so the format was not
bumped. **`US_LEVEL`** (a global byte: 0 NORMAL, 1 HARD, 2..10 MAX ..
MAX 9X) holds it decoded: set at the race's arm (so from the grid to
RESULTS it is the race's level — the ending reads it there to scale its
fireworks) and wherever the menu reads the level. `OPT_HARD` still means
"HARD or above" for any reader of the bit. A DEBUG session plays every
level and writes nothing to the battery, as before.

One event and one car, per level (GRAND FINAL's prizes 1st..6th; the
AEGIR LM's price and resale; the SPORT ECU's price):

| level | GRAND FINAL 1st..6th | AEGIR LM | its resale | SPORT ECU |
|---|---|---|---|---|
| NORMAL, HARD | 60,000 34,000 20,000 11,000 6,000 2,500 | 250,000 | 150,000 | 900 |
| MAX | 54,000 30,600 18,000 9,900 5,400 2,300 | 275,000 | 165,000 | 1,000 |
| MAX 2X | 48,000 27,200 16,000 8,800 4,800 2,000 | 300,000 | 180,000 | 1,100 |
| MAX 3X | 42,000 23,800 14,000 7,700 4,200 1,800 | 325,000 | 195,000 | 1,200 |
| MAX 4X | 36,000 20,400 12,000 6,600 3,600 1,500 | 350,000 | 210,000 | 1,300 |
| MAX 5X | 30,000 17,000 10,000 5,500 3,000 1,300 | 375,000 | 225,000 | 1,400 |
| MAX 6X | 24,000 13,600 8,000 4,400 2,400 1,000 | 400,000 | 240,000 | 1,500 |
| MAX 7X | 18,000 10,200 6,000 3,300 1,800 800 | 425,000 | 255,000 | 1,600 |
| MAX 8X | 12,000 6,800 4,000 2,200 1,200 500 | 450,000 | 270,000 | 1,700 |
| MAX 9X | 6,000 3,400 2,000 1,100 600 300 | 475,000 | 285,000 | 1,800 |

**The all-out circuit** (round 4; the owner on NEON HARBOR, the fourth
circuit a career meets: "those cars should go ALL out there, full speed,
like I do"). On a circuit listed in `ALL_OUT_TRACKS` (NEON HARBOR) the
rubber band is one level milder — HARD's row on NORMAL, none on HARD
(until the rubber-band pass the rivals were never eased there; decided from
data, the balance record §7 "rubber-band": exempt, one 4.3 s mistake cost
the class car at its ceiling STREET CUP 1, with HARD's row it won and the
quickest one- or two-part car a new career brings was still 2nd) — and every
rival's driver takes the line's corners at its pace or more and uses all of
the car's top speed (corners / top: `FLATOUT` 100 / 100 %, `RUSH` 101,
`FULL` 102, `PUSH` 103, `ACE` 104, all at 100 % of the top speed:
`field_design.py drivers_for`; and, for these fields, seven quicker in the
corners: SURGE 1.06 … MANIAC 1.20, the round-4 remediation). The fields
there (the owner: "NO car reachable from a new profile with one or two
parts" may win; phase 2): every car of the event's class or a lower one
with its best two parts — GLACIER X4 and BISON V8 included — by the best of
the bracket, is behind the pole car at the flag (`ALLOUT_WIN`, with its
start cost in), and the class car at its ceiling still wins (`CEIL_WIN`).
Cars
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

**SAKURA RING's bus-stop** (phase 2; the owner: the cut across the grass
between its bends could be taken with no penalty, coming out well ahead).
Its dip is 126 texels deep (was 64) with 56-degree sides (were 45), its
corners R 60 as before, and the pocket it encloses — the ground a car
crossed cutting from the first bend to the last — and the outside of its
bends and flat are WALLS past their kerbs
(`art/fgt/tracks/track_defs.py` `pockets`, `scene_core.Fields`); the
circuit re-rendered, the lines re-baked (every line still 6 texels or more
on the tarmac: the bake's own check). In a SPARRA RS with its two best
parts from top speed (the record §2): before, a flat cut across the grass
took 444 ticks against the late15 driver's braking 533; now every line
that holds the throttle — into the pocket, scraping a wall, wide, or
late15 held — is at least 32 ticks slower than the best braked run (487
against 455), and a car on a wall drives off it and rejoins
(`test_sakuras_bus_stop_cannot_be_cut_or_run_wide`).

**SAKURA RING's Lantern Step** (int8; the owner: "add a 2nd one of those on
the opposite side of the track, but, make it a curve, then a short
straight, then another curve"). On the front straight before the start
line (control points 1..4): a step into the infield with the bus-stop's
depth, sides and R 60 corners, 320 texels of straight, a step back out;
the start line moves to the straight after it. Both chicanes are walled
right behind the kerb on both sides, 120 texels either side of them. The
owner on the walls: "No change needed to hitting the wall behavior." — so
the rule is: no cut over grass, sand or run-off beats the best clean line;
a wall slide is accepted. On the int10 floor (the SPARRA RS with its best
two parts, from one state) a wall slide gains 10 ticks through the Lantern
Step (486 on a braked line with 4 wall ticks against the best clean line's
496; the int10 audit-1's finer search: 484 against 498) and 14 through
the bus-stop (450 against 464). The Lantern Step is a braking zone for
a line that keeps off its walls; the quickest line that never brakes,
493, rides them (10 wall ticks, no grass) and is 3 ticks under the best
clean braked line — accepted under the same rule. (int8 measured every
never-braking line 46–52 ticks slower and wall-slide gains of 1–3 ticks;
the int10 merges moved those.) The record §7 "int8", "int10", "int11";
`test_sakuras_lantern_step_cannot_be_cut`.

**NEON HARBOR's Warehouse split** (int9; the owner: "Y splits and merges.
Not a lot, not on every course. Definitely 1 in the neon harbor tracks.").
On the top straight (Signal Tower to the Dog-Leg) the road forks round a
walled warehouse block and joins again: two MIRROR-IMAGE branches, 80
texels either side of the centre line (an arc of R 600 to the lattice
slope 1/3, a short diagonal, an arc back, 130 texels parallel, the same
back in: `track_defs.py` `splits`, `trackgeom.split_profile`), from 100
texels after Signal Tower to 230 before the Dog-Leg (x 880–1880 at y 720;
stations 358–420, waypoints 120–139). Each branch is 1,020 texels against
the centre's 1,001; the kinks are R 600, flat out for every stock car.
- **Geometry.** The centre line runs on straight down the island; a split
  is an offset profile b(s) on it (`CenterLine.br`). The floor's distances
  are to the nearer branch (`scene_core.Fields`), the road's edges are the
  branches' outer edges plus one closed chain round the island
  (`edge_chains`); the island is the city's own wall ring round a
  warehouse roof, hazard stripes at its two noses and a fork sign on the
  roof. The floor: 196 tiles (was 186).
- **The race's waypoints** stay on the centre line, in the island; the
  path record's flags byte carries b (bits 1..7; the waypoint is
  axis-aligned, asserted). `fgtr_track` widens a waypoint's box by b
  ACROSS the road only, so a car on either branch counts every waypoint
  and is past it where it always was (the running order, US_PLACE, is
  distance down the straight on either branch). The rescue (SELECT, the
  stuck rule, the lost line) and the drive home after the flag use the
  branch on the car's side of the centre (`fgtr_wp_pt_far`); WRONG WAY
  needs nothing (the branches turn 18°). The minimap draws the two
  branches (2.5 of its pixels apart) and not the centre between them.
- **The rivals.** Each line is baked to a branch (lines_bake.py
  `split_sides`): INSIDE (cars 4, 5) the right-hand one, on the inside of
  the Dog-Leg; MIDDLE and WIDE (cars 1–3) the left; the lanes their own
  side. A line's byte there is its offset from its branch; the kernel adds
  the branch's offset on the line's side wherever it reads a line's
  offset (`fgtl_br`: `fgtl_dread`, `fgtl_ddiff`, `fgtl_dat`,
  `fgtl_pline`) — the right of travel there is exactly 0 / 1.0, so
  `fgtl_dn` takes the 16-bit sum — and a push is held to FGT_LN_ROOM of
  the BRANCH's centre. No change of line between the branches begins from
  32 stations before the split to its end (`fgtl_xok`: a pass looks only
  at lines on its own branch there, a car goes home after it); everything
  else — the pass rule, the merge's "lines meet: the one behind yields" —
  is the kernel as it was.
- ROM0 2,365 → 2,010 B free (FGT_PROFILE 1,975 → 1,620); FARCODE
  26,246 → 26,161. Per tick: nothing measurable. The profiling build,
  PRO TROPHY 3 with the sweep's driver, the rivals' stamps (rival_cost.py's
  rule) on ticks with a car in the split against the rest: NTSC mean 37.9
  / 37.8 lines, 99th centile 59 / 59, worst 75 / 87; PAL 35.3 / 35.4, 55 /
  55, 79 / 91; the whole race tick NTSC mean 64.9 / 65.4, worst 103 / 118.
  Whole races frame by frame (`frame_scan.py`): STREET CUP 1 NTSC 219 of
  262, PAL 281 of 312; PRO TROPHY 3 231 / 276; none dropped.
- **The no-shortcut rule** (`test_neither_branch_is_quicker_for_any_car`):
  from one restored state ~430 texels before Signal Tower to past the
  merge, the best run on each branch: PICO 13 586 / 587 ticks, MERIDIAN
  GT 448 / 449, AEGIR LM 396 / 398 (0.03 s); every mirror pair of runs within a
  tick or two.
`tests/test_forge_gt_split.py`; the record §7 "int9".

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

**The field** (phase 2; `tools/fgt/field_design.py`, its docstring the
rules; the record `docs/audit/forge_gt-phase2-balance.md`). Each event's
five rivals are DESIGNED from the rivals' exact laps (`lines_model.py`,
from the ROM's own bytes) against the player's MEASURED solo laps
(`tools/fgt/solo_laps.json`: a lap is a function of the car's five levels,
measured by `field_sweep.py --flying --levels`, by each driver of the
bracket) of the builds the owner's rules name, which `tools/fgt/builds.py`
makes from the catalogue. "A good driver" is the best of the bracket
(sweep, late, late3, brake; on each circuit the ones that decide it:
`solo_laps.CIRCUIT_DRIVERS`). The rules, as the designer holds them:

- the event's class car at its CEILING wins: the pole car is behind it at
  the flag by `CEIL_WIN` (1.5 s) with the race's cost in — from the back of
  the grid a car pays 0–6.5 s more than its solo laps (a standing lap, five
  rivals to pass), measured per event from whole races (`START_COST`);
- a REACH car (any car of the event's class or a lower one with its two
  quickest parts) wins only narrowly: by no more than `REACH_WIN` (2.5 s),
  its own cost in (`REACH_COST`); on NEON HARBOR none wins at all
  (`ALLOUT_WIN`, 0.5 s behind) — rule 2;
- the STOCK class car with the careful (sweep) driver makes the podium:
  the pole car 0.8 % a lap quicker than it (rule 5: the leader has a pace
  margin), cars 1..4 slower than it;
- where those cannot all hold (an empty window: `tests/test_fgt_tools.py
  RULE_EXCEPTIONS` names each), rule 1 first — the ceiling car wins;
- passes (rule 5): car 1 starts behind car 2 and car 3 behind car 4, each
  quicker than the car ahead of it, so each is held up and passes (a rival
  asks to be let by 1.56 % quicker: §1.2 "Held up"). The grid is not the
  pace order; the lines still go by grid place;
- (int8, the owner: "make them varied", "the long tail with gaps") the
  pole car is kept; behind it the four are searched for together: no two
  of the five share a (model, tune), three tune steps and three models at
  least, cars one class either side of the class car's; in pace order
  (car 3, car 4, car 1, car 2) at 1.0, 3.5, 6.5 and 10.0 % slower than the
  stock car's sweep lap on NORMAL (−4.5, −2.0, +1.0, +4.5 % on HARD), each
  at least 2.0 % a lap and 1.0 s over the race behind the one ahead, the
  gaps growing down the order; on NORMAL the nearest at least 2.5 s slower
  over the race than the stock car, every one at most 106 % of the stock
  car's top speed — 97 % for cars 3 and 4 on the flat-out circuits (RED
  MESA, SAKURA RING), where the targets move with the quickest car that
  leaves (`field_design.py`; ROOKIE CUP 1 keeps its int7 field: only three
  slow (model, tune) pairs exist in its class range, the record §7 "int8");
- every rival is held to its car's ceilings (§1.1), so the last events'
  pole cars need quick-cornering drivers: round 4's all-out drivers
  (SURGE … MANIAC) are allowed on every circuit.

HARD's fields, the same way against HARD's earnings model (§1.2
"Difficulty"). Reproducible: `field_design.py --design [--hard] --write`
gives the catalogue's fields (`test_every_field_is_the_designers_own`),
and each pole car is inside its window or a named exception
(`test_every_pole_car_keeps_the_owners_rules_on_the_measured_laps`).
Measured in whole races (the record §7): the class car at its ceiling wins
all twelve on NORMAL; the stock car with the sweep's driver is 2nd on all
twelve; rivals pass each other one to three times a race (none on the
HARD GRAND FINAL; before phase 2, none in the races measured); HARD's
plausible build wins all twelve; the purse's build is 2nd or 3rd on the
first three HARD events; on NEON HARBOR no reach car wins.

---

## 2. The picture

```
   lines 0..23     HUD: BG3 text + OBJ (badge, speed, rev bar)
   lines 24..71    sky: BG2 512-px panorama (HDMA BG2HOFS: lines 0..23 the
                   empty far band, 24..71 the near), over a per-scanline
                   COLDATA gradient; minimap on BG3 (rows 3..8)
   ─ line 72 ───── the seam: BGMODE 1 → 7, TM switched, by split_band's two channels
   lines 72..223   Mode 7 floor, per-scanline perspective (2 indirect HDMA
                   channels into a 256 KB pose blob); the gradient continues
                   below the seam as distance fog; cars are OBJ
```

All eight HDMA channels are in use in the race: two for the mode/layer
split, two for the Mode 7 matrix, three COLDATA planes (the red one writes
CGADSUB with it: the seam haze, §2.1), one BG2HOFS.

### 2.1 The camera — one source

`tools/fgt/geometry.py` is the only place the camera is written down. The
pose blob, the cars' projection tables, the software preview, the sky's
recipe and gradients and the tests' model of the picture all import it;
the engine reads the `.inc` it emits.

**Camera d** (the owner's choice from the camera study, 2026-11-22; the
study and its prototype: `<resume>/camera_proto/camera_options.md`, branch
`claude/fgt-camera-proto`): a pinhole 37.2 texels above the ground, focal
length 224 px (a 59.5° lens), geometric horizon on line 57, the seam on
line 72 (the sky band is 32 % of the screen), the player's car on line 202
(57.5 texels ahead), far clip **556 texels** at the seam — 43 % farther
than the camera before it (30.5 up, focal 192, horizon 81, seam 96, car
line 200, far clip 390). Floor lines showing ground beyond 150 texels: 41
(24 before).

- **The cars' art is the old camera's.** Each size tier is seen 0.3..1.1°
  steeper than its frames were rendered (31.8° → 32.9° for tier 0), which a
  30-px sprite does not resolve, so the frames were kept: `RENDER_H_CAM` /
  `RENDER_FOCAL` hold the art's camera and `render_depression_deg` is what
  `render_car.py` renders from. A car is still 30 px wide on the car line.
- **A floor taller than a pose.** 152 floor lines, poses of 128 rows (512 B,
  so the blob stays 256 KB). The top 104 lines (`POSE_UNIQUE`) have a row
  each; the bottom 48 share a row in pairs, each at the scale of its pair's
  middle: at most a quarter of a line forward and 0.6 px sideways at the
  screen's edge, in the bottom third where a texel spans 3–5 lines
  (`geometry.drawn_fwd` / `drawn_scale` are what the PPU draws there; the
  tests' model uses them). Exact rows would need a 1 KB stride: +256 KB of
  the 290 KB the image had free. ONE work-RAM index table serves both
  matrix channels — `[72, ptr] [repeat 104, ptr] {[2, ptr + 4(104 + q)]} × 24`
  — because pose *p* − 128 (the C/D row) sits at *p*'s offset in its own
  window; the channels differ only in DASB. `fgtp_set_pose` rewrites the 24
  pair pointers in VBlank when the pose changes.
- **The streamed window goes ahead of the camera.** The 128 × 128-tile
  window must hold every texel the camera can show, for any heading: around
  the pivot that caps the far clip at about 450 (the far corners). So
  `fgtr_camera` puts the window's centre `STREAM_AHEAD` = 160 texels ahead
  of the pivot along the view (`ES_FGT_M7ORG` +8 / +10), and `fgt_stream`,
  its arm and the scene's seed upload read it: the farthest texel shown is
  479 texels from the centre (the window reaches 504). Turning moves the
  centre (160 × the turn rate: ~3.7 texels a frame in an 80°/s hairpin) on
  top of the car's own speed; the streamer's 2 + 2 slices a frame cover it
  (§2.3, measured in HANDOFF §3 "camera d").
- **Projection tables** of 960 entries reach 575 texels; a rival is drawn
  out to the far clip.

512 headings are baked (0.7° apart); row *p*'s C/D pair is row *p* − 128's
A/B pair, so one blob feeds both matrix channels.

**The finish orbit** (the owner: "the rotation from behind the car to the
side of the car after you finish the race ... a full rotation"; branch
`claude/fgt-orbit`). In the 330-tick hold after the player's flag the
camera turns once round the player's car and is behind it again for the
hand-over to RESULTS. Only the heading turns: `fgtr_orbit_far` sets
`US_CAM_H` to the chase heading (the racing camera's quarter-gap ease onto
the car's heading) plus `US_ORB`, the offset for this tick of the hold from
`fgt_orbit.inc` (`geometry.orbit_offsets`, written by `gen_tables.py`): 12
ticks of the chase view, then one turn whose angular speed rises and falls
on a half-cosine over 72 ticks at each end (peak 280 units, 1.54°, a tick),
complete at tick 318. Everything else follows from the heading, so the orbit
keeps the race camera's height (37.2 texels) and distance (the car 57.5
texels ahead on the car line): `fgtr_camera` puts the pivot and the streamed
window's centre along the new heading, the floor and the sky turn about the
car, and the car's view angle (`CAR_H − US_CAM_H`) walks its 64 frames round
— side and front at the race elevation, no new art. Ticks, not frames: a
PAL hold is 275 frames, an NTSC one 330.

- **Rivals:** from the player's flag to RESULTS, a rival within
  `ORBIT_CULL` = 112 texels of the player's car on both world axes is not
  drawn (`fgtc_orbit_far`, one box test in the projection): 112 − 57.5, so
  no rival drawn is ever nearer the camera than the player's car, and none
  piles slivers onto its lines. Only the picture: nothing in the race reads
  it, and no rival's pace changes, so every place and finishing tick is the
  race's (measured with and without the orbit: identical, frame for frame).
- **HUD:** the badge, LAP n/n, the final time and FINISH stay; the speed,
  the rev bar, the corner arrow and the minimap's dots (OAM 8..23) are
  parked every frame, and the gear, the unit and the minimap's cells are
  blanked one text row a frame from the flag (`fgth_orbit_far`, `US_ORBT`),
  so the flag's frame pays for none of it. No puffs after the flag (born at
  the rear wheels as seen from behind); sparks still come from the car.
- **START** in the hold goes straight to RESULTS (phase 3; not on a PAL
  catch-up tick, and not in the hold's first 12 ticks — a START that resumes
  a pause on the finishing tick lets the flag fall in that same tick), the offset held where it was through the fade. The place
  and time are the flag's either way. The hold is only reached by the flag:
  a pause's RESTART or EXIT, a DEBUG session's exit, an abandoned race never
  orbit.
- `US_ORBX` (nothing in the game sets it; `fgtr_arm` clears it) is a test's
  switch back to camera d's hold: no offset, no cull, the full HUD, START
  unread.
- **Streaming:** the window's centre, 160 texels ahead of the pivot, swings
  round a ~180-texel circle with the heading — across both axes at once —
  on top of the car's own run home. On NTSC and on natural PAL (a two-tick
  frame in five) the floor is the world's on every frame of the orbit
  (frame_scan `--floor`, HANDOFF §3 "orbit"). With EVERY frame of the hold
  forced to two ticks (`--two-ticks-home`, a frame-time stress) the window
  fell behind on three circuits of twelve (a stale edge of 1 to 47 tiles
  on 2 or 3 of 56 checks): the centre ran two tiles a frame on one axis,
  the race's whole pace, with FGTS_ONE's two tiles of dead zone on top.
  (int21) In the hold the streamer may stage THREE slices an axis on every
  frame (FGTS_SLOTS; the race keeps two, FGTS_PACE, and its FGTS_ONE rule):
  0 stale tiles on all three, the dearest frame after the flag 261 of 312.
  Pulling the centre toward the car while the orbit runs (a smaller swing)
  does not work: below ~150 texels ahead of the pivot the view's far
  corners leave the window at some pose.
- **Cost:** ROM0 +42 B (three `jsl` hooks and the puff's phase test);
  FARCODE +938 B (the three routines and the 662-B table). Frame time: see
  §5 and HANDOFF §3 "orbit".

**The sky band** is 72 lines: the HUD's 24, then 48 of panorama. Each
theme's 512 × 72 panorama (`art/fgt/sky/themes.py`) keeps its horizon
scenery against the horizon (24 lines higher than before, as the horizon
is); the clouds and moons, which had a far parallax layer of their own on
lines 24..47, would now sit under the HUD, so they are in the near layer's
sky behind the scenery, and the far band (`SKY_SPLIT` = 24) is the HUD
strip and holds nothing. The gradient's stops were redrawn with it
(`grad<t>.json`: the old lines 0..48 squeezed behind the HUD, 48..95 moved
up 24). The minimap is 6 × 6 cells (48 px, a texel × 3 >> 8) on text rows
3..8; the start lights hang from line 34, under the rev bar (the dots on
the bar's lines left no slivers for gantries there too); the pause panel's
last two rows are over the far floor, so its sprites are in front of the
cars in OAM (§2.4).

**Distance fog** (`sky_convert.add_fog`, a theme's `"fog"`): the floor
lines' COLDATA add ramps from 15 % of the far clip (line 157) to k × C at
the seam, f ** 0.8 with f linear in ground distance; C is what the theme's
ground needs to become the sky's own colour on the horizon line (each
channel ≥ 0), so the far floor fades into the sky it meets and the far
plane's shimmer (2.5 texels a pixel at the seam) and its hard edge go with
it. k = 0.85; NEON HARBOR has its own magenta (9, 2, 11) at k = 1, the
night asphalt being too dark for the sky's colour alone to show. It is the
same data on the same three channels as the haze it replaces: no CPU, no
channel. 54–68 of the 152 floor lines carry an add of 2 or more (the old
haze: 26–32 of 128). Additive colour only brightens, and the cars (OBJ)
are outside colour math, so a far car is not fogged.

**The seam haze** (playtest 1, the owner: "a flat single background color
here when this should be a using color math to create a fog towards white";
branch `claude/fgt-nt-horizon`). The band they saw was the panorama's own
far-ground strip: 2–9 lines of one paint colour (the floor's far edge
colour) under the scenery, outside colour math. The floor (Mode 7, lines
72+) and the sky (Mode 1, BG2) never share a scanline, so they cannot be
mixed pixel for pixel; both are now fogged by the same per-line add into
one haze instead:

- **CGADSUB per line.** `fgt_gr` (the red plane's channel) is mode 1 and
  writes CGADSUB then COLDATA's red byte every line: $21 (add, BG1 +
  backdrop — what the static register held) everywhere, $23 (BG2 too) on
  the **scenery's haze lines**, `top` to the line over the strip (the
  strip's own lines stay $21: what stands in the strip keeps its colours —
  nt3h2, GRAND CIRCUIT's stand). Still four sky channels, eight in the race;
  one more HDMA byte a line (224 × 8 master clocks a frame, ~1.3 lines).
  A theme's gradient slot is 896 B: CGADSUB + red pairs, then green and blue
  (`tools/fgt/pack.py`, `tests/fgt_drive.py sky_lines`).
- **The scenery's feet** (haze lines above the strip, all opaque): the add
  that takes the scenery's mean colour toward the haze, `lift` × (line
  fraction) ** `gamma` of the way at the strip — the dark feet fog, the
  light ones clip to white, the tops stay untouched (a silhouette against
  the glowing sky above `top` keeps its colour: BG2 is out of the math there).
- **The strip** is CLEAR in the panorama (`themes.ground_strip`), so it
  shows the backdrop plus the line's add: the haze itself, a straight ramp
  from the scenery's foot as the picture shows it (that line's mean, fogged)
  down to the floor's seam line as the floor shows it on average (ground +
  its line-72 add). No line of it is the line before it twice over
  (`sky_convert` refuses a three-line flat run).
- **The floor** fogs as before (`"fog"`: from, gamma, k), now toward the
  haze: the seam line's add is k × (haze − ground), each channel at least
  enough to reach the backdrop (the strip cannot go below it). An add keeps
  the floor's own detail: its far rows show through the fog.
- **The haze** (`grad<t>.json "haze"`): the sky's colour just above the
  horizon taken `white` of the way to white (or a `colour`), never darker
  than the ground. Per theme in HANDOFF §3 "seam haze".

Cost: no CPU (all ROM tables), no new channel, ROM +2,464 B (the gradient
blob 7,392 → 9,856), FARCODE ±0 (the arm's table loop). Tests:
`tests/test_fgt_sky_convert.py` (the per-line math, the strip's ramp, the
scenery's ramp, three refusals) and `tests/test_fgt_horizon.py` (every
layout's screenshot: the panorama + each line's math pixel for pixel, no
three flat lines, the seam's mean steps, the far floor's detail).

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

**The SPARRA RS's driver** (the owner: "move the driver in the Sparra
convertible to the left when MPH is enabled, and to the right when KMH is
enabled"; and, of the arms, gloves and wheel the first way of doing it lost:
"That needs to be corrected when the 6MB lands"). The SPARRA RS is the one
open car. Its driver sits on the car's LEFT with mph (US left-hand drive) and
on its RIGHT with km/h, and he moves on the next draw when SPEED is changed on
OPTIONS. Every place the car is drawn follows this: the race (the player's car
and any rival SPARRA, at every size grade) and the turntable that HOME,
DEALER, GARAGE, the tune shop and the ending's podium all share. The title's
car is a closed supercar painted into the title picture, so it has no driver
to move.

The engine draws half the 64 view angles as H-flips of the other half, so a
driver baked into one seat changes seats on every mirrored angle. **So the
car has two frame sets** (art bible §2, "The driver"):

- **set L**, the model's own frames: the driver in the car's left seat, with
  his arms, white gloves and a black wheel; the right seat empty, its back
  and headrest showing;
- **set R** (`car1r_...`, `show_car1r`): the same with him in the right seat.

Set R's two end-on views (a = 0, 32) are set L's mirrored, pixel for pixel —
the same car end-on with the driver in the other seat — and the converters
hold them to that, so a mirrored view meets an unmirrored one without a pop.

**Choosing the set at draw time.** An H-flip carries the driver into the
other seat, so the frame drawn comes from **set L exactly when mph XOR the
frame is flipped**, and from set R otherwise. Picking a set is picking a ROM
row: set R is row 8 of the car directory (`fgt_car_dir`) and of the showroom
blob (`fgt_show`), one past the eight models (`tools/fgt/pack.py`).

- **Race** (`fgt_cars`): the frame id is `tier << 8 | flip << 7 | set << 6 |
  angle`. `fgtc_frame` sets the set bit (`FGTC_SETR`) from the flip and the
  options byte for a SPARRA RS. A set change is a different frame, so it is
  uploaded like an angle change and never adopted as a flip-only change;
  `fgtc_try` reads the directory's row 8 for it. The sprites draw the frame
  the slot HOLDS, so their flip and their tiles change in the same VBlank.
- **Turntable** (`fgt_show`): `SH_HAVE` holds the frame with its flip and its
  set (`fgsh_key_far`, far code); the blob row is 8 for set R. The sprites
  draw the flip of the frame the slot holds (before, they drew this tick's
  flip, so a frame waiting on its upload was drawn flipped the wrong way for
  a frame).
- **What went.** The palette swap (int19's units seat): the figure in each
  seat, the two helmet entries 6 / 8 painted lamp white and trim grey per
  draw, the race palette state's bit 3, `SH_SEAT`, `fgtc_seat_st_far`,
  `fgtc_seat_far` and `fgsh_seat_far`. None of it was kept: with two sets
  nothing needs painting, the SPARRA's glass has its own ramp in 6..8 again
  (`paints.json` has no "own" colours), and the VBlank hook is back to the
  wheels and lamps. Keeping the helmet entries would have saved nothing and
  cost an entry per seat.
- **Cost.**
  - ROM: set R is 160,512 B of race frames, 33,792 B of turntable frames and
    924 B of directory. The claims grew by 66,460 B (`fgt_cars` 44 → 45
    windows, `fgt_show` 9 → 10, `fgt_car_dir` 7,392 → 8,316 B): the car
    frames' claim already had 4.4 windows of padding. Free after: 2,039,336 B
    by §3.1's count. (int20, merged with the revisits, whose six worlds had
    taken most of that room and cut the car frames' claim to the 40 windows
    its eight rows fill: back to 45, 290,504 B free; §3.2.)
  - Main thread, race: per car a tick, a model test; on a SPARRA RS the
    flip / units test (about 12 cycles a car, 30 more on a SPARRA,
    by the instruction table). Measured with line-and-dot stamps around
    `fgtc_tick` (a scratch profiling build, the same tree built with and
    without the set choice): ROOKIE CUP 2, three SPARRAs, 900 race frames
    each unit, the player's SPARRA steered both ways — the tick is 309 master
    clocks dearer on average with mph and 385 with km/h (0.23 and 0.28 of a
    line; the tick is ~33.5 lines), and the dearest tick 1,028 / 1,156 master
    clocks dearer (0.8 of a line).
  - Main thread, turntable: `fgsh_key_far` once a tick, measured the
    same way on the DEALER's SPARRA through two turns: 192 master clocks
    (mph) and 201 (km/h) dearer on average, 0.15 of a line.
  - VBlank: nothing (the uploads are the ones a turn always made; a SPARRA's
    flip-only change, a slip of one angle either side of dead astern, is now
    an upload).
  - ROM0: the profiling build has 550 B free (margin 512); the turntable's
    key is far code to keep it so.

### 2.3 The world: streaming a torus

A circuit is 512 × 512 Mode 7 tiles; the PPU's map is 128 × 128. As the
camera origin moves, the rows and columns entering the window are read from
the ROM world into work RAM during the frame and written at their wrapped
map position in VBlank — two rows and two columns a frame, which covers two
race ticks at the highest top speed in the game (the PAL case, §4). (int21:
the buffers hold three of each, used only in the finish orbit's hold, §2.1.)

Since camera d the window is centred 160 texels ahead of the camera (§2.1),
so turning moves it too, and a fetch is not free: a row costs ~9 lines, a
column ~19. On the race's dearest frames — a PAL frame that runs two race
ticks, and any frame whose race tick has left the beam on picture line 75
(`FGT_STREAM_LATE`) or later, such as every race's launch — the scene asks
for `FGTS_ONE`: nothing while the window is under two tiles behind on both
axes, a slice an axis at two, the full pace past two (the window reaches
25 texels past the farthest texel shown, so two tiles of lag show nothing
stale). The other frames' 2 + 2 catch up; HANDOFF §3 "camera d" has the
checks.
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

OAM: 0..23 HUD (in front), 24..27 effects, 28..51 the pause panel (paused
only; in front of the cars since camera d put its last rows over the floor),
52..87 cars (six a car, nearest first). CGRAM: 0 backdrop, 1..15 text,
16..47 sky, 48..127 floor, 128..223 one palette a car, 224..239 HUD and
effects, 240..255 the pause panel's glass.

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

The title is a picture in two 4bpp layers, with BG3 text and sprites (§3,
"The title's effects" and "The title's evening"): the car, the road, the line
and the logo on BG1 (640 tiles, five palettes, every tile with priority), the
sky on BG2 (256 tiles, three palettes, no priority) — so a sprite of priority
2 is behind the first and in front of the second. The power-on intro (§3, "The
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
| `$7400` 1,024 | the panel map (BG2: the title has no panels, and the sky's map is in it) |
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

**The enhanced build's opening** (`make forge_gt_msu1`; `opening_spec.md` is
what the player sees). One scene more, `opening`
(`game/forge_gt/msu1/scenes/opening.asm`), which only that build composes
(`tools/fgt/msu1_game.py` adds `game/forge_gt/msu1/*_add.toml` to the game's own
manifest), holds the logo AND the film player, so the emblem is never without a
picture:

- the emblem is eight sprites whose tiles ($7500, 1,024 words) are outside
  everything the film writes; the card stands in the film's buffer A tiles,
  which are not written before picture 1; the logo's colours are in the
  film's CGRAM;
- picture 0 streams into buffer B and the shared tiles during the three frames
  before beat 10, and the first flip, in the top band above the emblem,
  writes the film's 256 colours and shows BG1 instead of the sprites;
- everything is counted in display frames from the MSU-1 track's start
  (beat 0), off scene_mgr's VBlank count: `tools/fgt/opening_pack.py` turns a
  beat into a frame for each console, `tools/fgt/open_fx.py` draws the logo's
  two timelines with it;
- the title's sound bank is loaded whole before beat 0, paused, and MAIN waits
  for the driver to acknowledge a command: the S-DSP is in reset and mute
  while TAD's loader runs and until the driver has cleared its echo buffer,
  and the console plays the cartridge's sound through it. The song is
  unpaused 2.784 s (its lead-in) before beat 126;
- the evening's clock is set from the frame the song started on
  (`fgev_on_song`);
- a press, and a film that is not standing on its last picture in time, cut to
  the settled title: two black frames.

**The arrival** (`game/forge_gt/msu1/arrival.inc`; data and its proof
`tools/fgt/arrival_fx.py`). The film ends in the title's own picture without
its logo, so the title takes over under it and the screen never goes dark:

- the stream stops on the first still picture in buffer A (`op_seek` cuts the
  count). Buffer B is free: a list of copies (`ar_list`) puts the title's tiles
  there from ROM through the player's own three windows a frame (state
  `FV2_ST_GUEST`), never more than VBlank's 5,120 B in one;
- one VBlank changes BGMODE, maps, tile bases and all of CGRAM. The cells where
  the logo will be have tiles without it, coloured from what is off the screen
  (six entries of BG palette 0, the stars' in the sky palettes); the title's
  tiles 0..255, still under buffer A, stand a second time over tiles the bars
  hide;
- the bars are the INIDISP gate's counts and window 1; when they are gone the
  gate's HDMA channel carries WH1, the beam's edge, a line at a time;
- the beam is BG3 (2bpp, 16x16 tiles) on the subscreen, added by colour math;
  the logo is 58 sprites holding exactly its pixels, masked by window 1, each in
  one of seven palettes by its distance behind the beam;
- the tick that stages beat 126 runs the title's enter without its uploads and
  registers (`title.asm live_far`) and makes it the running scene; that VBlank
  (`live_nmi_far`) writes the picture's map with the logo, points BG2 at a second
  copy of the sky's map, and sets the title's registers. The next four frames of
  the flash send what the sprites and the beam stood on.

With no chip, no usable `.msu` or no track, MAIN goes to the title scene and the
intro above plays, frame for frame. `make forge_gt_msu1_check` is the console
test build: the player's fault totals on the settled title while X, Y, L and R
are held. What differs from the lineage the player came from is in
`opening_port_notes.md`.

---

## 3. The program

`game/forge_gt/main.asm` composes kit features (scene manager, input, fade,
OAM runtime, split band, region, audio) with this rail's own. The code bank
is linked at `$80:8000` and runs in FastROM; ROM blobs are placed by the
allocator across the 32 KB windows of a 6 MB ExHiROM map (section 3.1,
`allocator/rom_maps.py`, `vendor/rom/exhirom_6m.cfg`).

**Two code banks.** ROM0, the bank at `$80:8000` (32,704 B), holds the main
loop, the NMI, the menu and the race. Code that does not have to live beside
them is in **FARCODE**, linked at `$FE:8000` — FastROM like `$80`, a window
the ROM map gives the linker (3.1), 32 KB: the title scene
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

**A third code bank, in the enhanced build only**: window 190 (`$FF:0000`, FastROM;
`engine/features/fgt_msu1_rom`) holds the MSU-1 driver, the film player and the
opening scene, under FARCODE's rules (jsl in and out, DB 0, far tables by long
addresses). Its VBlank and IRQ work is called by `jsl` / `jml` from the stubs
in `$80` and `$00`: only the opening runs it.

`make rom0-check` (`tools/fgt/rom0_check.py`, in `make gates`; tests in
`tests/test_forge_gt_rom0.py`) fails when ROM0 has fewer than
`FGT_ROM0_MARGIN` (512) bytes free, and holds the rules above on the image
itself: every instruction's opcode byte is decoded where the debug info ld65
writes beside the ROM says a source line put an instruction (a macro's
expansion and the TAD objects included), so it sees no `jsr` / `jmp` across
the bank line, no return of the wrong width (a `jsl`-entered routine that
leaves by `rts`, a `jsr`-entered one by `rtl`), no DB-relative access to and
no 16-bit pointer (an immediate, a `.word` table, a split `.lobytes` /
`.hibytes` table) to a far label. It fails when a code byte has no line info
(an object assembled without `-g`), and checks the `FGT_PROFILE` build too. A
finding in a routine no flow reaches — from the vectors and the tables,
through every branch (unnamed labels too), jump, call and fall-through — is
reported, not failed (the title's copy of `fgt_screen` has bar routines the
title never calls). What it cannot see: a jump through a table read at run
time, an instruction written as `.byte` (data to it), and a DB-relative read
in `$80` code that names a far label through an equate. On the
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
|dy| under 256 texels — is heard on the other effect channel, louder the
nearer and alongside about 3 dB under the player's engine, never above it
(measured on the S-DSP; each rival effect has its own loudest, the loops not
being equally loud: `fgsn_rival`, one pass over the five rivals' positions,
no multiply; until 2026-12 it was 160 texels and 8–12 dB under, which the
owner could not hear): one near, its own
family's loop at the pitch its own curve gives for the speed it is doing
(the automatic box's map), dropping 108 cents as it passes (a 54-cent doppler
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

**The pause menu** (`engine/features/fgt_hud/fgt_pause.asm`; the owner: "the
pause menu should have a 'restart race' and 'exit to menu' option if you
want to quit without saving progress"). START pauses the race on the grid or
racing — never after the flag, when the result is the race's — and the
menu opens under the PAUSE banner (which takes the lights' place, on the
panel's top edge): RESUME, RESTART RACE, EXIT TO MENU, in the front end's
colours (white, the cursor's item gold behind a '>'), with its move and
select sounds.
- **The glass panel** (nit, the owner: "place that inside a blue/black panel
  that is identical to the main race/garage/dealer/etc. menu"). The front
  end draws a panel on BG2 (4bpp) behind its BG3 text; the race's sky band
  has no BG to spare and the glass top edge has seven colours, more than a
  2bpp text tile holds, so the race draws the SAME tiles as 16x16 sprites:
  a 4x4 block of the nine glass pieces (`fgpm_glass`, cut from
  `fgt_ui_panels.bin` at assembly), whose 16x16 windows are the corner, edge
  and interior pieces; OBJ palette 7 (CGRAM 240..255, claimed by `fgt_hud`,
  free in the race) loaded at the scene's enter from the HOME screen
  palette's panel slot (what CGRAM held there is written back at the exit);
  OAM 28..51, three rows of eight. The text is the ordinary font on BG3, in
  front of every sprite, as in the front end. The panel is 15 x 6 cells at
  rows 5..10 — it ends at line 87, above every line a car is drawn on (the
  far cars' tops are below 93), so no car can be in front of it — and the
  PAUSE banner sits on its top edge at lines 24..39 while paused (other
  banners keep their place; the corner arrow is down while paused). Its
  sixteen slivers a line leave room for the minimap's dots and the far cars'
  boxes (`dropped_sprite_pixels` reads 0 under it).
- **Its tiles borrow the start lights' cell A** of the HUD's dynamic strip,
  which is out of sight while paused (the banner holds OAM 0..5): staged
  through `fgt_cars`' one-upload-a-VBlank stage as the menu opens, with the
  HUD told to fetch nothing into it, and restored the same way as it closes,
  in the VBlank that takes the sprites away (a frame later if a late frame
  left the stage taken). On the grid the strip's first twelve cells go back
  to the image `fgth_arm` uploads and the HUD forgets its lights and banner
  cells (and wants no banner); racing, cell A gets its green back. This also
  ended an int8 fault: the PAUSE banner's tiles share the red lights' cell,
  and a pause on the grid used to bring the reds back with "PAU" on them.
- **RESTART RACE** runs the race scene's exit and enter again through the
  fade (the phase machine's own request: `sm_request` refuses the scene that
  is running), so every race variable is armed afresh from the orders the
  menu left: the same car, field, difficulty and start lights; the circuit's
  song is loaded again (from its top) in the fade's frames.
  `test_a_restarted_race_runs_exactly_as_a_fresh_one_on_hard` drives a
  restarted race and a fresh one under the same pad and finds them identical
  frame for frame.
- **EXIT TO MENU** goes to EVENTS — where RESULTS' CONTINUE goes — with the
  menu's song faded in as after RESULTS.
- **Nothing of the attempt is kept**: the race writes the career nowhere (the
  prize, progress, best lap, course record and battery write are all
  RESULTS', which only a finished race reaches), and the menu drops the lap
  splits (`US_LAPN`). In a DEBUG session EXIT lands on EVENTS, not HOME, so the
  DBG career is not begun again.
- **Sound.** The pause still sends the driver's PAUSE (every voice keyed off,
  effects held too); the menu's first sound asks it, a command a frame, to
  STOP_SOUND_EFFECTS (the engine's held note, the rivals', any cut-off cue)
  and then PAUSE_MUSIC_PLAY_SFX, and holds the engine and rivals' sends while
  the menu is open (`fgsn_menu`). A pause left with START alone sends nothing
  more than before. A restart or an exit asks for no engine voice during the
  fade, and the song load that follows resets the driver: nothing is left
  sounding.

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
(`SV_PB`, bytes 54..65: "Lap times and records" below), (int9) each
car's final drive (`SV_FINAL`, byte 66) and (max modes) the difficulty
level (`SV_LEVEL`, byte 52: §1.2 "Difficulty"; each garage record's byte 5,
`SVC_LEVEL`, the level the car was bought at) and (the ending) the
CHAMPION mark (`SV_CHAMP`, byte 71: §3 "The ending") and (int17) the MAX
run (`SV_MRUN`, byte 67: §1.2 "Difficulty"); bytes 68..70 are spare. Every byte from `SV_CREDITS` (4) to the block's end (71) is in the
checksum (`fgsv_sum`). The battery holds **three** of them (216 bytes; slot *s*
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
  the circuit and the course record AT THE RACE'S LEVEL with its holder's
  initials (int26: labelled "HARD RECORD" etc.), as they stand after this race, and a gold banner a row — NEW PERSONAL BEST, NEW COURSE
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
  (revisits) A revisit layout's best is its own, in the career's revisit
  block (`US_RVPB`, battery `fgt_rvpb_ram`: §3.2), so a revisit lap is
  never compared with the first visit's.
- *The course records* — (int26) **a table for each difficulty level**
  (NORMAL, HARD, MAX .. MAX 9X: eleven), each a record a track layout
  (twelve): the record lap in ticks and the three initials of whoever holds
  it — the cartridge's, shared by every career, like an arcade's high-score
  table, but a HARD lap is held against HARD's table only. One block
  (`LR_*`, 796 bytes: 4 + 11 × 12 × 6), claim `fgt_lrec_ram` after every
  older block. Its own magic word ('L' and `FGT_LREC_VERSION`, *not*
  `FGT_SAVE_VERSION`: the careers' magic word is that version, and bumping
  it would wipe them) and checksum (the magic plus every word from
  `LR_TAB`). Every battery claim is pinned (`at`) where int20..int25 put it
  — careers $000, the old table $0D8, the revisit bests $124, the new block
  $154; the allocator packs the largest claim first and would otherwise
  have put the new block at $000. 1,136 of the 2 KB battery's bytes.
  Read into work RAM (`US_REC`) once at power-on (`fgsv_rec_boot_far`,
  FARCODE). If it fails either check — a new battery, or one an earlier
  build wrote — work RAM gets every level's SEEDS and then the old table's
  player records (the migration, below), marked to be written; they reach
  the battery with the next save (nothing is written at power-on: a DEBUG
  session may follow). On RESULTS the race's best lap is held against the
  record of the race's level (`US_LEVEL`, set at the race's arm) on its
  layout (`fgsv_cr_x`); an equal lap is not a record. A record beaten
  writes the lap and the career's initials into that level's table only;
  `fgsv_save` writes the block only when it changed (so a torn write while
  buying a part cannot take the records with it). The board labels the
  record with the level's name — "NORMAL RECORD", "HARD RECORD", "MAX 9X
  RECORD" (the panel holds 13 cells there) — and the banner stays NEW
  COURSE RECORD. Rivals never set a record; only the player's laps count.
  Erasing a career clears every byte of its slot — its bests with it — and
  never touches the records. There is no way to reset the records short of
  a blank battery; one could be a held combination on DRIVERS asked twice
  like an erase (not built: §8).
- *The migration* (int26, `fgsv_rec_migrate`; the owner's cart holds three
  careers and an int2x table). When the per-level block fails its check and
  the int20..int25 single table (`CR_*`, 76 bytes, 'R' + `FGT_SAVE_VERSION`,
  claim `fgt_rec_ram`, still at $0D8) passes its own, each of its twelve
  records is read: a record that is one of the seeds a build shipped (exact
  ticks and initials on its layout: `rec_seeds.py PAST_SEEDS`, every
  12-record seed table in every build delivered, int20..int25) was never a
  player's and is left (the new seed stands). Any other goes to the table of
  the level of the career whose initials hold it — the battery's careers
  that pass their check, each level as `fgt_level_far` reads it (`SV_LEVEL`
  held to the career's top open level; an old HARD career's `OPT_HARD`) —
  NORMAL when no career has those initials or several at different levels
  do; it replaces that level's seed only if quicker (a slower one is
  dropped: a rival there is faster). Read only: the careers and the old
  table are never written (the old table never again). The 40-byte format
  before int20 fails the 76-byte checksum and is simply reseeded.
  `tests/test_fgt_records.py` holds every rule on hand-built batteries.
- *The seeds* (`tools/fgt/rec_seeds.py`, a build step:
  `build/fgt/fgt_records.inc`; int26). Each level's first record on a
  layout is its **leading car**: the quickest flying lap any rival of that
  level's field there runs — the event held on the layout, its NORMAL field
  on NORMAL and its HARD field from HARD up — each rival's numbers as the
  race's arm resolves them at that level (`rival_car`: on MAX nX the corner
  paces and top speed × (1 + p), the top speed held at FGT_LV_SPD_MAX, the
  pull × (1 + p)² on the stretched row, the followers' braking × (1 + p)²:
  `fgt_maxlv.asm`), alone on its grid place's line (`lines_model.py`, as
  `field_design.py`). Then **minus 3 ticks, no margin**: the course-records
  measurement (2026-12-06, 72 races on int25) found the rivals lap at the
  model's time (287 of 313 un-eased laps within 0.1 %), slower in traffic,
  and never more than 3 ticks quicker than it; so no rival's real lap can
  come in under its level's record, and a player sets one only by
  out-lapping the fastest car. The model's laps are whole ticks, so nothing
  is rounded up. (Until int25 there was one table for every level, seeded
  at the quickest designed lap + 1 % (`MARGIN`): the leader lapped about
  1 % under it, so a player keeping up with it set a record finishing 2nd —
  the owner's report, SUNSET BAY, ROOKIE CUP 1 — and at the MAX levels every
  rival was under it, by up to 48 % at MAX 9X.) The holder is that rival's
  driver: the first three letters of the driver's name
  (`gen_game_data.py DRIVERS`, invented words). The Makefile makes it from
  `gen_game_data.py`, `gearing.py`, `fgt_maxlv.asm`, the lines and the stat
  tables, so when the fields or the rivals' pace are re-balanced the seeds
  follow. `rec_seeds.py --show` prints every seed and which rival set it;
  the int26 table is in `<resume>/records/int26_NOTES.md`. `rival_car`
  agrees with the stats a race's arm resolved, read on the console, for
  every rival of the 72 measured races (NORMAL, HARD, MAX, MAX 9X: 1,800
  numbers, 0 differ), and `tests/test_fgt_records.py` races every level on
  three layouts (every layout covered) and finds no rival's best flying lap
  under its level's record.
- *DEBUG sessions.* The laps are timed and shown and held against the
  career's best and the stored records, and the banners show; nothing is
  saved (`fgsv_save` writes nothing). The session's career is a work-RAM
  career like any other, so its best lap there moves with it; the course
  records are the cartridge's and a DEBUG race only compares against them —
  `US_REC` is not changed, so the session's later races are held against
  the stored records too.

**DRIVERS, NEW DRIVER, OPTIONS.** Three more pages of the same list-and-
detail menu. DRIVERS is where the scene now opens (outside a DEBUG session:
"The code" below — in one, neither DRIVERS nor NEW DRIVER is ever shown): it reads each slot into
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
**A new career's unit follows the console** (the owner: "let's make MPH the
default when you start the game. Or, if you're able to read the region
hardware at startup, change the default appropriately"). The kit's `region`
feature reads the console's region line ($213F bit 4) once, at power-on.
`fgsv_new` starts a career at mph on an NTSC console and at km/h on a PAL
one. A Japanese console is NTSC as well, and the hardware cannot tell it from
a US one, so it starts at mph too. Only a NEW career follows the region (a
new slot, and a DEBUG session's fresh DBG career). A saved career keeps the
unit it was saved with, on any console. The title screen shows no unit. The
weights follow SPEED as before, so a new NTSC career also shows pounds.
`test_forge_gt_region.py` checks this under the emulator's NTSC and PAL
settings: the options byte in work RAM and in the battery slot, and the race
HUD's label in VRAM.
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

- **No profile is chosen or named** (the owner, round 4 int7: *"Make sure
  these writes and prompts for profile setup are no-ops and get skipped when
  debug mode is active."*). The title's START in a DEBUG session asks the
  menu for HOME, not DRIVERS (`title.asm`), and the menu's enter
  (`menu.asm mn_debug_enter`) begins a fresh career in work RAM there
  (`fgsv_new`), names it **DBG**, opens it (`mn_open`: every event unlocked,
  SV_PROG = 11, and the purse raised to 5,000,000 CR — every car ten times
  over) and gives it `US_SLOT = FGT_SLOT_DEBUG` ($FF), which is none of the
  battery's three slots. DRIVERS and NEW DRIVER are never shown: `US_PAGE`
  is never either of them at any frame of the session. HOME's B, which
  leads to DRIVERS outside a DEBUG session, is refused with the deny sound
  (and saves nothing); NEW DRIVER's B and DRIVERS' A / Y are the only other
  ways into or around those pages, and both pages are out of reach. Every
  DEBUG session therefore starts from an empty garage — the car to be
  tested is bought and upgraded each time, as the owner asked — and no
  career on the battery is opened in one.
- **Nothing is written to the battery.** `fgt_save`'s `fgsv_save` and
  `fgsv_erase` write no cartridge RAM while US_CODE is set — every save point
  (a purchase, a sale, a part, a change of car, an option, a result) keeps
  the career in work RAM only. Defence in depth: they also write nothing
  when `US_SLOT` is past the battery's slots (`>= FGT_SLOTS`, so
  `FGT_SLOT_DEBUG` cannot alias slot 0 through `fgsv_base`'s noise rule),
  HOME's SAVE is refused, and DRIVERS' erase is refused. All of cartridge
  RAM (2 KB) stays byte for byte as it was before the code; after a
  power-off or reset every career loads exactly as before and nothing of
  the session remains.
- **On screen:** HOME's SAVE row is greyed out (the dim text set locked
  events use) and reads DEBUG MODE, and the cursor never lands on it (the
  list stops one short; A on SAVE is refused too, should it ever be reached).
  Nothing else on the menus announces it — the session's initials, DBG,
  are kept in work RAM only and shown nowhere (the owner: *"Gray out the
  save option and have it say debug mode. That's all you need to do for on
  screen notice."*).

Prices, prizes and the cars' handling are the game's own.

**The title's effects** (`engine/features/fgt_title`, data from
`tools/fgt/title_fx.py`, made from the converted title picture so the
sprites sit on the pixels the PPU draws). All sprites, opaque, OBJ palettes
0..2; OAM 0..5 the glow, 6..9 the glints, 10..57 the sweep:

- *The sweep.* 48 16x16 sprites hold every coloured pixel of the logo's
  letters lit within its own colour. The OBJ window hides them except inside
  two slanted bands (12 px, a 4-px gap, 4 px; a pixel left every two lines).
  The windows come from two indirect HDMA channels, one a window (WH0/WH1
  the wide band, WH2/WH3 the thin one: nt8, one channel of mode 4 before),
  that read a ROM blob holding each window's words for every line at every
  band position, so moving the bands is two pointers a frame, written into
  the back one of two sets of tables and swapped in through the scene
  manager's channel shadow. The bands cross in 105 frames of every 256, the
  first as the fade-in ends — counted in frames, so every 4.3 s for 1.75 s on
  NTSC and every 5.1 s for 2.1 s on PAL. (nt8) The windows are on (TMW) only
  while a sweep runs, a sweep waits for a cycle with no train in it, and
  while the moon is up window 2 is a box over the moon below line 31 instead
  of the thin band ("The title's evening"). (Measured: the HDMA's first entry count is the picture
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
(167–168 before), the frame a code press lands on 34; no frame missed. (nt8,
with the evening: 39 at most, while a train passes.) The scene leaves the OBJ window off and
its sprites parked for the menu. Other ideas, built and not:
[`title_ideas.md`](title_ideas.md).

**The title's evening** (nt8; `engine/features/fgt_title/fgt_evening.asm`,
data `tools/fgt/title_night.py`, art `art/fgt/ui/compose_night.py` and
`art/fgt/ui/blender/scene_title_night.py`). The owner: *"Sunset to night. I
also want to consider adding stars, a moon rise, and then how we get the
screen back to the sunset starting condition when the song repeats"*; and of
the lit line behind the car, *"Is that a train? I'd like to make it into a
Japanese high speed rail and have it zoom by, left to right, then right to
left. Alternate directions every 10 seconds."* (It was a grandstand's roof.)

One loop of the title's song, 61.25 s, is one evening:

| s into the loop | |
|---|---|
| 0–12 | the sun sinks behind the line; from 5 s the sunset turns to dusk |
| 12–25 | night falls (20 s); 44 stars come out, each at its own moment, two in three of them twinkling |
| 18–46 | the moon rises behind the line on the left, orange, then pale |
| 46–53 | stars and moon fade into dawn |
| 51–61 | the sun comes back up where it set, and the picture is the sunset it began as |
| 3.4, then every 10.2 | a train, 3.3 s: out (left to right) and in by turns, six a loop |

- *Time is colour.* The scene is rendered at four times of day and quantised
  **jointly** (`art/fgt/ui/quantize_joint.py`): a pixel is the list of its
  four colours, a palette entry is such a list, and distance runs over the
  list. So one set of tiles is right at all four, and only CGRAM changes. The
  way between two times is taken in Oklab keeping its chroma (night's blue to
  dawn's pink is grey half way otherwise), worked out offline, and written as a
  **script**: every CGRAM word and star cell that changes, 5,993 entries of
  three bytes, due by eighths of a second. No channel of the picture moves by
  more than one step of 31 at a time. At most 16 entries a VBlank, 4 while a
  train's tiles go too. Its last entries bring every colour home.
- *The clock* is the song's: units of an NTSC frame, 3,681 a loop, in 3,063
  frames on PAL by an exact remainder; it starts when the driver reports the
  song playing plus the song's two-bar lead-in, whenever the intro ends or is
  skipped. Coming back from the menu's exit window loads the song again, and
  the evening starts again with it.
- *Sun and moon* are four 16x16 sprites each, priority 2: they set and rise
  behind the line, the trees and the logo by the layers' own order. Their
  colours are the spare end of the glints' palette, so the sun can fade in
  with the picture while the intro still has OBJ palettes 3..7. *A star* is
  another tile in its sky cell (84 tiles, where the panels' would be).
- *The train* is 26 16x16 sprites that never move, priority 3, and a film of
  98 frames, one every two frames of picture (300 km/h at the scene's scale: a
  car length every nine film frames). It is cut out in the art where the car,
  the line and the logo are in front. A film frame is at most 87 tiles, stored
  as runs out of one bank of 1,020 tiles, and is written half in each VBlank
  into the buffer that is not on screen; then every sprite's tile number turns
  bit 7 over. Odd passes run the film backwards. The lamps of both ends are
  one colour, for the two are never on screen together: white from a pass's
  first frame (the end that leads), red from the middle of the film on (the
  end that trails), whichever way it runs.
- *A sweep of the logo* is refused while a train is on or due within a
  sweep's length; the secret code's sweep then waits for the train to have
  gone, and one that is running when the code lands ends on that frame.
- *START* does not stop it: the evening, the train and the effects run on
  under START's sound and the music's fall until the screen is black
  (`leaving_far`, `scenes/title.asm`; 56 frames, 39 lines at the dearest).

Cost: the two whole ROM windows 126 and 188 (given back by the audio export,
with the owner's leave; 1,662 B of them left between them); 3.5 KB of FARCODE,
the sky's map in it; 8 B of ROM0. The settled title ends 39 lines into
the frame at most, on either console, and its busiest line holds 30 of the 34
slivers the PPU draws. `tests/test_forge_gt_title_night.py` holds all of this
to the PPU's own memory, every frame of a loop, on both consoles.

To change the evening: the picture is `scene_title_night.py` (renders in
`art/fgt/ui/renders/night/`, `fg:` and `sky:` jobs at 768 672 64), then
`compose_night.py`. The train's frames are not checked in: render
`train:sunset:0:99` and `train:night:0:99` at 512 448 12 into a folder and run
`compose_night.py --train DIR` (it stops if the train touches the border the
frames were rendered in). Times, colours of the sun, moon and lamps, and
the passes are constants in `title_night.py`.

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

**The ending** (`engine/features/fgt_end`, data `tools/fgt/end_fx.py`; the
owner: *"Do we have an ending for this game? ... I think winning the race
should be the requirement."* and *"The ending should have something, like
fireworks, that increase in quantity at each Max level. Not that anyone will
ever see the 9x ending."*). Winning the GRAND FINAL — first place, not a
podium — owes one ending: RESULTS banks the race as always (prize, best
place, laps, the save) and, for that win, raises the career's CHAMPION mark
and notes the ending (`fgen_win_far`, from `res_apply`); its CONTINUE then
goes to the ending's page (`MP_END`, `fgen_pick_far`) instead of EVENTS,
once. 2nd place in the final, or a win anywhere else, goes to EVENTS as
before; the earlier events keep their unlock rules. After the ending the
menu is on HOME and racing goes on (free play).

- *The page.* One more menu page, on the event backdrop (the pit lane at
  dusk) darkened to night by the colour-math unit (the fixed colour 9 / 9 / 4
  subtracted from BG1 and the backdrop: the panels, text and sprites keep
  their colours). Four sections; START or A skips to the next, the roll and
  the hold straight to HOME:
  1. *The title card* (6 s): GRAND FINAL in a heading panel; on the glass
     card C H A M P I O N in gold, then DRIVER (the initials), CAR (the car
     in use), TIME (the final race time RESULTS was handed, `m'ss"cc`) and
     LEVEL (the difficulty level's name); (int16) when the win opened a
     level, a gold line centred on row 20, "MAX UNLOCKED!" .. "MAX 9X
     UNLOCKED!" (`EN_UNL`, set by `fgen_win_far`: the level above the one
     won, if it was not open before — never on NORMAL, where HARD is open
     already, at MAX 9X, on a level already won, or in a DEBUG session).
  2. *The podium* (8 s, a blanked reload): the player's car on the
     turntable's spot (`fgt_show`, turning, no class badge), standing on a
     blue panel with a gold "1" (two 8x8 sprites); CHAMPION, the initials,
     the car, the time and the level up the right; fireworks over it.
  3. *The credits roll*: those lines roll up and the credits come up behind
     them — SUPERFORGE GT, AN ORIGINAL GAME; DESIGN AND CODE, THE FORGE
     CREW; CARS AND CIRCUITS, MODELLED IN 3D AND RENDERED FLAT; MUSIC AND
     SOUND, ELEVEN SONGS WRITTEN FOR THIS; RIVALS, NINE DRIVERS, ALL OF THEM
     MADE UP; TEST DRIVER and the player's initials — a pixel a frame (BG3
     scrolled in VBlank, `fgt_text_bg.asm fgtb_vofs_nmi`; a row is drawn into
     the map row that has just left the top, 28 pixels before it comes up
     at the foot), until THANKS FOR PLAYING is on the middle row.
  4. *The hold* (3 s), then HOME through a blanked reload, which disarms the
     page (its sprites parked, colour math off, 16x16 sprites back).
  The music: the title's theme from the card (the results tune faded out
  first), the menu's song again on HOME.
- *The fireworks* are 8x8 sprites (the page selects 8x8 / 32x32: the car is
  two 32x32 either way): a shell rises from below the picture, slowing, and
  bursts at one of six heights (taken in turn, spread: 0 3 1 4 2 5) into
  nine particles — an outer ring of five and an inner of four, at one of
  three sizes and two rotations — that spread, slow (a quarter of their speed
  off every fourth frame), fall and fade through five tiles (star, plus,
  spark, dot, ember) in 56 frames, in one of three palettes: GOLD, ICE and
  ROSE, the front end's own gold, blue and red text hues as ramps from
  white-hot to ember (OBJ palettes 5..7). Each burst plays a firework sound
  (a low thump and a dying crackle; a low-priority effect, `firework`)
  panned to its column, at most one every ten frames. Eight tiles in all
  (the "1" is two of them), uploaded into the spare columns of the
  showroom slot's first tile row (`fgsh_fx_far`); the code and the data are
  in FARCODE.
- *How many: the level.* `fgen_level` is the one place the level is read:
  0 NORMAL, 1 HARD, 2..10 MAX, MAX 2X .. MAX 9X. Fireworks in the air at once
  **F(L) = 2 + L** (NORMAL 2, HARD 3, MAX 4 .. MAX 9X 12), each launched
  about a firework's life (~120 frames) / F(L) after the last (gaps 63, 42,
  32, 25, 21, 18, 16, 14, 13, 11, 10 frames): a straight line, so every
  level of the ladder adds one more firework in the sky than the one below.
  MAX 9X uses every slot (12 x 9 = 108 particles); a level past 10 is capped
  there. A launch never shares a frame with another, and one that finds its
  slots busy waits a frame. A shell climbs 29–39 frames (slowing 3/16 px a
  frame, bursting at 1.5 px a frame); a burst lasts 72. Measured (firework
  sprites in OAM, every frame of the podium's frames 100..480,
  `test_the_fireworks_grow_with_the_level_capped_inside_their_oam_claim`):

  | level | F(L) | mean sprites | most at once |
  |---|---|---|---|
  | NORMAL (0) | 2 | 12.5 | 18 |
  | HARD (1) | 3 | 18.8 | 27 |
  | MAX (2) | 4 | 24.8 | 36 |
  | MAX 9X (10) | 12 | 72.3 | 84 (of 108) |
- *The scanline limits.* Every firework sprite drawn is counted in the two
  8-line bands its lines can touch, and one that would put either band past
  22 is not drawn that frame. With the car (2 sprites, 8 slivers on its
  lines) and the "1" (1 a line), no line holds more than 25 sprites or 31
  slivers, inside the PPU's 32 / 34. The test reads OAM every frame of the
  podium at every level and works the lines out from it.
- *The CHAMPION mark* (`SV_CHAMP`, the career's spare byte 71, inside the
  checksum): the highest level the final has been won at, + 1 (0 never) —
  raised by a win, never lowered by a later one at a lower level; a zeroed
  byte is "never", so no format bump. It is saved with the win by RESULTS,
  before the ending is shown: the ending writes nothing, so neither a skip
  nor a power cut in it can leave the career half-written. Shown on HOME and
  on DRIVERS (the cursor's career) as a status, not a menu row (int17,
  audit A1-2: under the list in the cursor's gold it read as a seventh
  item): one line, "CHAMP MAX 3X", on row 4 at the right, under the
  credits box and right-aligned to its last digit (columns 18..29 at the
  longest), above the list panel and out of its column, in the text set's
  green. The backdrop there is clear art between the box's bottom edge and
  the panel's top border (int17b: under the title tab, where int17 first
  put it, the tab's edge, the backdrop ring and the class badge crowded
  it); `test_the_champion_mark_sits_on_clear_backdrop_on_home_and_drivers`
  checks every pixel of its cells in screenshots. The line is the one
  stated exception to "text inside the panels" besides the tune shop's
  FITS and FINAL rows (`test_menu_text_stays_inside_its_panels`). A DEBUG session plays the
  ending; its career in work RAM carries the mark, and nothing reaches the
  battery (`fgsv_save` writes nothing in one).
- *With the difficulty ladder* (merged in int16): `fgen_level` reads the
  ladder's `US_LEVEL` (0..10) — set at the race's arm and again by RESULTS'
  `res_apply` (its prize and unlock reads) just before `fgen_win_far`, so the
  mark and the card are the level the GRAND FINAL was raced at; nothing else
  in the ending reads the difficulty. On a MAX level a GRAND FINAL win pays
  the level's prize (x (1 - p), RESULTS) and plays the ending. The test hook
  `US_ENDLV` (non-zero: the accessor returns it less one; zeroed at
  power-on, never written by the game) stays, and the tests set levels 2 and
  10 through it; `test_a_grand_final_won_at_max_3x_through_the_ladder_pays_and_plays_the_ending`
  takes the ladder's own path (OPTIONS, the hook off): MAX 3X's card, mark
  5 and prize, then MAX 2X's (the mark kept), MAX 3X's fireworks at least
  MAX 2X's (measured 36.5 / 46 against 30.7 / 37, mean / most). Since the
  unlock rule (§1.2) the mark is also what opens the MAX levels, so the
  same byte both records the win and opens the next level; the unlock tests
  (`test_a_new_career_offers_normal_and_hard_…`, `test_a_hard_win_opens_max_…`,
  `test_a_career_saved_above_its_open_levels_…`,
  `test_a_debug_session_offers_every_level_…`) read the OPTIONS row and
  the card's row 20 in VRAM and SV_CHAMP on the battery.
- *Cost.* ROM0: 113 B (the page machine's seven hooks, three thunks, the
  roll's VBlank write; 1,404 B free on the shipping build, 1,014 B on the
  profiling one). FARCODE: 3.3 KB (code, the credits, the tiles and
  palettes). No ROM blob, no allocator window. Work RAM: 1,136 B of the
  menu's scene RAM (shared with the race's); 4 B global. OAM 8..119, OBJ
  palettes 5..7 (the menu's only other OBJ user is `fgt_show`, 0..7 and
  palettes 0..4). The audio data: +47 B (the `firework` effect).
  The frame cost at MAX 9X, NTSC (US_LOAD_V, lines of work after VBlank
  began, of 262): the card 13; the podium and the roll with up to 84
  firework sprites 120–174 (a roll frame that also clears a row and draws
  the next is the dearest); the blanked reload that draws the podium 230,
  under forced blank; no frame dropped from the card to HOME (the ending's
  tick counter steps once a frame: `test_unskipped_the_ending_runs_to_home_and_no_frame_overruns_at_max_9x`).
  PAL's frame is 312 lines and runs the same work.

**The garage.** Four slots, eight cars: a full garage says so (GARAGE FULL),
and Y in the garage sells the car shown for 60 % of its price (max modes:
of the price paid — on MAX, the level's price then). The parts on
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

### 3.1 The ROM map: 6 MB ExHiROM

The image is **6 MB, ExHiROM, FastROM** (map mode `$35`), so that each
circuit can get a harder revisit variant in a later sprint. The owner plays
on a 1992 SNES with an FXPak Pro, and chose 6 MB because that is where
retail games stopped. Until int18 the image was 4 MB LoROM.

**Why ExHiROM and not ExLoROM.** ExLoROM was the first choice, since the
code was LoROM throughout. Two things rule it out:

- **Mesen2 does not map it.** The core this project tests on, and upstream
  Mesen2 master, set an ExLoROM flag on map mode `$22`/`$32` but map the
  image as plain LoROM (`BaseCartridge::RegisterHandlers` has no ExLoROM
  branch). So the extra 2 MB is reachable from no bank, and the vectors
  are read from file `$7FFC`, not `$407FFC`.
- **Measured, not just read.** A probe image with a marker in every 32 KB
  reads the same file page from every bank under an ExLoROM header as under
  a LoROM one. `tests/test_fgt_exhirom.py` keeps that as a test, so a core
  update that starts mapping ExLoROM will show up.

ExHiROM is mapped the same way by Mesen2 (`ExHiRom`: `$C0-$FF` the first
4 MB, `$40-$7D` the rest, `$00-$3F`/`$80-$BF` their upper halves). The
FXPak's firmware (sd2snes `address.v`, mapper 2) agrees: ROM address
`{!A23, A21:0}`. Both detect it from the header at `$40FFC0` (Mesen2's
`0x408000` candidate; `smc.c`'s `0x40ffb0` candidate with its bonus for
map `$25`). The two retail ExHiROM games (Tales of Phantasia, 6 MB, and
Dai Kaiju Monogatari 2) used the same layout; fullsnes, "ExHiROM Files".

**The windows.** `allocator/rom_maps.py` is the one source. The allocator
still packs 32 KB windows; the map says where each window index lives. The
link config `vendor/rom/exhirom_6m.cfg` is generated from it (`python3
allocator/rom_maps.py cfg exhirom_6m`; a test holds the two equal). There
are 192 windows in **lanes**:

| lane | windows | CPU address | file offset | speed |
|---|---|---|---|---|
| ROM0 | 0 | `$80:8000-$FFFF` | `$8000` | fast |
| U1 | 1..31 | `$w:8000-$FFFF` | `$408000 + w × $10000` | slow |
| L1 | 32..63 | `$40+(w-32):0000-$7FFF` | `$400000 + (w-32) × $10000` | slow |
| U0 | 64..126 | `$80+(w-63):8000-$FFFF` | `(2(w-63)+1) × $8000` | fast |
| L0 | 127..190 | `$C0+(w-127):0000-$7FFF` | `2(w-127) × $8000` | fast |
| MIR | 191 | `$00:8000-$FFFF` | `$408000` | slow |

- **Windows 1..31 are where they were.** On ExHiROM, banks `$01-$1F`,
  `$8000-$FFFF`, are the upper halves of the extra 2 MB's banks
  `$41-$5F`. So window `w` in 1..31 is bank `w`, `$8000`, slow, exactly as
  on the 4 MB LoROM image.
- **The slow lanes come first.** The allocator fits each claim into the
  lowest window that takes it, so every claim that fits there stays in slow
  ROM. On the 4 MB image every data claim was slow (banks `$01-$7D`, 8
  clocks a byte). The two exceptions are the bank-tiled blobs longer than a
  slow lane: the worlds (48 windows, U0) and the car frames (44, L0; 45 since the SPARRA RS's second frame set). The
  car frames are read by GP-DMA, which costs 8 clocks a byte from any bank.
- **Lanes and tiled blobs.** Within a lane, consecutive windows are
  consecutive banks at the same address. That is the promise every
  bank-tiled blob's reader relies on: chunk `i` at bank `T0 + i`, one
  window base for every chunk (`fgt_stream`'s MVN stubs, `fgt_floor`'s seed
  upload, `fgt_cars`' frame DMA, the poses, tiles, sky and showroom). So the
  allocator never lays a tiled run across a lane boundary. The claim sites'
  existing `.assert`s ("banks are not consecutive", "not window-aligned
  alike") would catch it if it did.
- **Upper-half lanes** are addressed in the banks whose `$0000-$7FFF` is the
  system area (`$80-$BF`, `$00-$1F`). A window there reads exactly as a
  LoROM data bank did: work RAM and I/O under any DB, ROM at `$8000+`.
- **Lower-half lanes** exist only in `$C0-$FF`/`$40-$7D`, where the whole
  bank is ROM. No reader of a lower-half window sets DB to its bank: they use
  long reads, DMA, or `[dp],y`. The only reader that sets DB to a data bank
  is `fgt_stream`, and the world is in U0.
- **Symbols.** The allocator emits `_BANK`/`_ADDR` (where the CPU reads the
  claim), `_WIN` (the window; the claim's segment is `BANK<win>`) and
  `_FILE` (its image offset). In `symbol_map.json` a rom claim's `start`
  stays its image offset, with `win`, `bank` and `addr` beside it.

**What the linker keeps.**

- **Window 0 is ROM0**, the code bank at `$80:8000`, file `$8000`.
  HEADER and VECTORS are at its end, as before.
- **Window 125 is FARCODE**, still linked at `$FE:8000` (file `$3E8000`;
  lane U0's `$BE:8000`).
  Both code banks keep their int18 addresses byte for byte, so stack
  contents and code pointers do not change.
- **Window 191 is the ROM0 MIRROR**, file `$408000`, which the CPU reads
  at `$00:8000-$FFFF`. On LoROM, bank `$00` was the same 32 KB as `$80`.
  On ExHiROM it is the upper half of the first slow bank. Three things read
  bank `$00`: the vectors and the header; RESET and the NMI stub, which run
  in bank `$00` before their long jump into `$80`; and every DB = 0
  absolute read of a ROM0 label. So `tools/fgt/exhirom_post.py` copies
  ROM0 there after the link, and bank `$00` is ROM0 again, byte for byte.
  The header therefore sits at both `$FFC0` and `$40FFC0`. It also keeps
  bank `$00`'s timing: it was a slow mirror before, and it is a slow bank
  now.
- **The audio export keeps its LoROM form.** It is still in windows 1 and 2
  (`$01:8000`, `$02:8000`, pinned by the tad claims), with TAD's LoROM
  build: the same bytes at the same addresses, read at the same speed.
  The first design used tad-compiler's `--hirom` export in a fast bank,
  `$C1:0000`. The lockstep showed TAD's loader then moved more bytes a
  frame, so audio RAM and the race's first tick both ran a frame early.

**The header and checksum.**

- **Fields.** `$FFD5 = $35` (from the config's `SF_LD_MAP_MODE`) and
  `$FFD7 = $0D`: 8 MB, the power of two that 6 MB rounds up to, per
  fullsnes.
- **Checksum.** It is the sum over the image as the cartridge mirrors it:
  the first 4 MB once plus the last 2 MB twice. That is fullsnes' rule for
  odd sizes, the one Star Ocean's 6 MB follows. `tools/fix_checksum.py`
  writes it into both header copies.
- **Battery RAM** moves from `$70:0000` to `$A0:6000`. Both the FXPak
  (`A21 = 1, A22 = 0, $6000-$7FFF`) and Mesen2's ExHiROM (`$80-$BF`)
  decode it there. Its contents and offsets are unchanged, so a save from
  int18 loads.

**Speed.** The first 4 MB of an ExHiROM cartridge exists only in banks
`$80-$FF`, which are fast with MEMSEL set. So a claim there is read at 6
clocks a byte where int18 read it at 8. GP-DMA costs 8 clocks a byte from
either. Speed matters more than it looks:

- **The audio CPU.** A frame whose work ends earlier writes to the audio
  CPU earlier, and the race's first tick waits on the engine voice's
  handshake with it.
- **The lockstep caught it.** The first design (the HiROM audio export in a
  fast bank, the claims in fast banks) started the race a tick early.
- **Hence the slow lanes first.** Only the worlds (48 windows) and the car
  frames (45, read by DMA) are in fast ROM — and, since the revisits, three
  revisit worlds (`fast = true`, §3.2) and, since int20, the scalar claims
  the full slow lanes pushed into window 120 (U0, `$B9:8000`): `fgt_proj_k`
  (read per car a tick by `fgt_cars`), the font and nine small palettes,
  4,416 B. The worlds are too long for a
  slow lane, so `fgt_stream`'s MVN and the surface reads in the race are
  that much cheaper. The load meter `US_LOAD_V` reads a line earlier on
  some race frames, and the audio CPU's sample phase drifts.

**Room.** int18's 166 claims (4,087,356 B) fill U1, two windows of L1, the
worlds' run of U0 and the car frames' run of L0. The map has 189 data
windows (6,193,152 B), so **2,105,796 B were free**; int18's 4 MB had
8,644 B free. (revisits) The six revisit layouts took most of it: §3.2.
(int20, the revisits with the SPARRA RS's second frame set, §2.2: 5,902,648
B of claims, **290,504 B free**; eight empty windows, U0 121..124 and 126,
L0 188..190; the slow lanes are full but for 8 B.)

- **Empty windows:** 64 of them. L1 has 30 (34..63, slow), U0 has 14
  (112..126 less FARCODE) and L0 has 20 (171..190).
- **Partly used windows:** another 8,644 B, the same tails int18 had.
- **Variants:** a bank-tiled variant world (8 windows) fits in L1, L0 or
  U0.

**Proven.**

- **Behaviour.** `tools/fgt/ab_trace.py` drives int18's 4 MB ROM through a
  scripted career and replays the same pads and pokes on the 6 MB one. The
  script covers the intro, the title, a race with a pause and a rescue, the
  race again, a power cycle, and the GRAND FINAL won and the ending played
  to HOME (13,856 frames in three power-ons). Every frame, work RAM, VRAM,
  CGRAM, OAM, the audio CPU's RAM and the DSP registers are compared.
  - **Picture:** VRAM, CGRAM and OAM are equal on every frame but one: one
    VRAM byte on one forced-blank upload frame in the ending, equal the
    next frame.
  - **Battery:** equal after the career.
  - **Work RAM:** equal but in three kinds of cell. First, those that hold a
    ROM address: the HDMA tables' banks, the car-frame and screen-fade DMA
    sources, the world chunk bank, the title's table banks, the showroom's
    chunk bank. Second, the load meter `US_LOAD_V`. Third, in the third
    power-on, the audio driver's handshake state, the stack and the music
    volume (`US_MVOL`) for the 450 frames around the forced race's end,
    which then agree again.
  - **Audio CPU:** its RAM and the DSP registers drift once a race is under
    way, in the first and third power-ons, because the world's fast reads
    move the CPU's writes in time. They do not drift in the second, whose
    race runs only its countdown and first seconds. Full figures are in
    HANDOFF §3.
- **The map, on the emulator.** `tests/test_fgt_exhirom.py` checks the map
  against the ExHiROM rule written out independently. On the emulator it
  checks every bank's mapping, and every ROM claim's bytes as the bus reads
  them at the emitted bank and address. A fixture linked with this config
  reads the new region's first, middle and last bytes by the CPU and by DMA.

### 3.2 Layouts: each revisit its own world

Every circuit is held twice in the career, and its second event races a
harder **layout** of it (the owner: *"When we revisit that track later,
let's narrow the lanes. I also want you to make some changes to the track
layout when we revisit these to add variety and make driving them more
challenging."*). A layout is a track in every sense the race reads; the
circuit is only its name, its sky and its song.

- **The ids.** `art/fgt/tracks/track_defs.py` `TRACKS` holds twelve
  layouts: 0..5 the six circuits' first visits, 6..11 their revisits
  (`revisit(c)`: the first visit's definition with the changes below). The
  event table's track byte (`fgt_event_tab` +0, `gen_game_data.py EVENTS`) is
  the layout; the menu copies it to `US_TRACK`, and the race's `FGT_TRACK` is
  it. **(new tracks) The circuit is a table, not `layout mod 6`:** a layout's
  record in `fgt_lparam_tab` (main.asm, far data: eight bytes a layout, from
  `tracks_convert.py layout_params` through `pack.py`) names its circuit —
  its sky (`fgtk_arm_far`) and its name (`fgt_track_names`, by
  `gen_game_data.LAYOUT_CIRCUIT`) — beside its waypoint reach, its flags
  (strict gates, cones, water), its physics profile and the plain tile under
  its cones. There are eleven circuits (`FGT_N_CIRCUITS`, a sky each: eight
  in `fgt_sky_chr`, three in `fgt_sky_chr2`, the window the audio export
  never filled); layout t is circuit t for 0..10 once the five new circuits
  are wired (`track_defs.WIRED`), layout 11 is circuit 5 reversed. The song
  is `fgt_track_song` by layout, built from `FGT_LAYOUT<t>_SONGC`: six race
  songs, a new circuit taking the nearest in mood. The battery's best-lap
  words are sized by `FGT_N_FIRST` (6), not by the circuits. The tools key a
  second layout of a circuit by `<circuit> REVISIT`
  (`gen_game_data.TRACK_NAMES`).
- **(new tracks) Layouts 6..10 are five NEW circuits**, each its own (its own
  name, sky, minimap, records at every level and personal best): 6 RUNWAY
  27, 7 ICE MIRROR, 8 MAPLE KNOT, 9 GREYWALL DAM, 10 SEVEN ARCHES — the game
  is eleven circuits and one reverse (layout 11, GRAND CIRCUIT reversed, the
  one revisit left; the table below is the history of the other five). What
  a layout tells the kernel is its eight-byte record (`fgt_lparam_tab`,
  from `tracks_convert.py layout_params`): circuit, waypoint reach, flags
  (strict gates, cones, water), road physics profile, plain tile, and the
  minimap's multiplier and origin. The sections "Strict gates", "Cones",
  "Road physics profiles" and "Water, and the rescue that reseeds" below
  are what those turn on. A battery from an earlier build is migrated once
  per new circuit (`fgt_save.asm`: the record block's version and the
  revisit-bests magic carry a mask of the layouts that are new).
- **Per layout:** the world, the 256-tile tileset, the 80 floor colours, the
  surface table, the path, the rivals' lines, the grid, the minimap, the
  course record and the personal best.
- **Each revisit is its own full world, not an overlay** (the owner's
  choice of 6 MB): so the race costs no more CPU on a revisit than on a first
  visit — no override blocks are looked up while streaming — except for
  where its world lies (below).

| circuit | revisit event | the layout | floor tiles | lines |
|---|---|---|---|---|
| SUNSET BAY | PRO TROPHY 1 | every straight back to the normal 48 texels (the first visit keeps 68) | 253 | the first visit's, byte for byte |
| PINE RIDGE | WORLD GP 2 | a dirt logging road: the straight from the return loop down to Timber Drop and the straight out of it, in the alpine theme's own dirt paint | 246 | its own (two dirt runs) |
| NEON HARBOR | PRO TROPHY 3 | a walled bus-stop chicane on the waterfront straight; rivals all-out as on the first visit | 204 | its own |
| RED MESA | WORLD GP 1 | a second dry wash through the Sun Bowl and the climb to the Rim | 244 | its own (two dirt runs) |
| SAKURA RING | PRO TROPHY 2 | a second walled bus-stop, on the back straight: three braking chicanes a lap | 252 | its own |
| GRAND CIRCUIT | GRAND FINAL | driven the other way round; every corner complex walled behind its kerb | 219 | its own |

**Where the worlds are.** The first visits' six worlds are the one
`fgt_world` claim (48 windows, lane U0), eight chunks a layout; each
revisit's is a claim of its own (`fgt_world6` .. `fgt_world11`, eight
windows each), wherever the allocator put it. A revisit world is `fast =
true`: the allocator packs it into a FastROM lane (`rom_maps.FAST_LANES`, U0
and L0) when a run is free there. Three are, since int20 (layouts 7, 10,
11: PINE RIDGE, SAKURA RING, GRAND CIRCUIT — U0 112..119 and L0 172..187);
SUNSET BAY's (6), NEON HARBOR's (8) and RED MESA's (9) are in the extra 2
MB's slow lanes (U1 21..28, L1 32..39 and 40..47), which costs `fgt_stream`
two clocks a byte more on its four slices a frame (§5 has the frame scans).
The revisits had four fast (RED MESA's too), with the car frames' claim
shrunk from 44 windows to the 40 its eight rows' 1,298,432 bytes fill; the
SPARRA RS's second frame set (§2.2, a ninth row) needs 45, and FastROM then
holds three runs of eight beside the first visits' 48 (U0 has 13 windows
after them, L0 19 after the cars). RED MESA's lost its run: its WORLD GP 1
measured 289 PAL lines slow against 290 fast (the revisits' scans), the
least sensitive of the four.

**How the race selects one.** `fgtf_select` (fgt_floor) reads the layout's
first world bank and window address from two far tables (`fgt_world_bank`,
`fgt_world_addr`, main.asm) into `FGT_WBANK` and `FGT_WBASE`: a chunk's bank
is `FGT_WBANK + (row >> 6)`, its row at `FGT_WBASE + (row & 63) * 512` —
`$8000` in an upper-half lane, `$0000` in a lower one, so every reader adds
the base rather than assuming `$8000`: the seed upload, the column kernel
(its Y cursor carries the base), the surface read under each car
(`fgtr_surface`, `fgtl_fsurf`). The row kernel's MVN names its source bank in
its operand: with twelve layouts in banks the allocator chose a stub per
chunk would be 96 of ROM0, so the one stub is in work RAM (`US_MVN`,
`MVN $7E,src; RTS`, written at `fgts_arm`, its bank byte patched per span),
reached by the same `jmp (ST_K0)` — low work RAM is mirrored in the code
bank `$80`. ROM0 came out 910 B lighter (the stub table, and the grid,
path-count and line tables moved to far data).

**The rivals' tables.** The station blob outgrew a window: it is one 64 KB
bank of the extra 2 MB (`fgt_lines_st_lo`, window 63, `$5F:0000`, and
`fgt_lines_st_hi`, window 31, `$1F:8000` = `$5F:8000`, both pinned), every
read `lda f:FGTL_ST, x` long-indexed across the halves (fgt_lines asserts
the pair). Sections byte-identical to one already baked are not stored twice
(SUNSET BAY's revisit points at its first visit's). Up to two runs of dirt
cells a layout (`LB_DF/LB_DT`, `LB_DF2/LB_DT2`; fgtl_pace compares both).

**Dirt that is not painted is refused.** Only the desert theme painted dirt
until now; a `dirt` stretch declared elsewhere changed the path's speeds
and the rivals' pacing but not the floor. `tracks_convert` now refuses a
layout whose dirt stretch's centre line is dirt on the floor under less than
95 % of it (`check_dirt_painted`). PINE RIDGE's alpine theme has its own
dirt paint, drawn only on a layout with dirt.

**Records.** Each layout has its own course record (`CR_*`: twelve, 76
bytes; int26: twelve a difficulty level, `LR_*` — §3 "Lap times and
records") and personal best. A first visit's best is the career block's
`SV_PB` as before; a revisit's is in a battery block of its own,
`fgt_rvpb_ram` (`RV_*`, 16 bytes a career, its own magic 'P' and checksum),
read with the career (`fgsv_rv_read_far`), written with it, erased with it —
so the career block keeps its layout and format, and an int19 career loads
byte for byte (no revisit best yet). The course-record block grew, so an
int19 battery's fails its check and is re-seeded (`rec_seeds.py`: a seed a
layout, from the rivals designed for that layout's events).

---

### 3.3 Strict gates (new tracks: RUNWAY 27)

Open concrete is as fast off the course as on it, so the rule that lets a
car that cut a corner find the line again (the lost-line seek: 24 waypoints
ahead, 96 texels either side) would make every cut pay. A layout's flags
(`LPF_STRICT`, from `track_defs` `strict`) turn it off. At the race's arm
`fgtr_lparam` (far code) fills the words the waypoint rule reads where it had
immediates — ROM0 is byte-neutral for it:

| word | any layout | a strict one |
|---|---|---|
| `US_WPREACH` | 40, or a constant corridor's half width + 12 | 76 on RUNWAY 27 |
| `US_WPOCT` | $FFFF: the box is a square | 1 + reach x sqrt 2 (108): an octagon |
| `US_SEEKN` / `US_SEEKR` | 24 waypoints, 96 texels | 3 waypoints, the reach: no seek |
| `US_LOSTWARN` | $FFFF: never | 120 ticks moving without a waypoint: OFF COURSE |
| `US_LOSTMAX` | 600 ticks: the rescue | 240 ticks |

- **The box is an octagon** on a strict layout (`fgtr_track`: inside the
  square, `|dx| + |dy|` must be under `US_WPOCT`), so the reach is the same
  across a diagonal leg as across a straight one. The square the spec's
  number describes reaches 107 texels along its diagonals, 43 beyond the
  cones: a straight line through the Hangar Row jog stayed inside every
  square, knocked twelve cones and was 10 % quicker than the tidy line (331
  ticks against 370); with the corners off it meets no waypoint for 240
  ticks and is fetched back (657).
- **OFF COURSE** is the WRONG WAY banner's cell and blink (`fgt_hud.asm`,
  patch 17: the HUD sheet's ninth cell row, `gen_hud.py`), shown first — a
  car off the course is told so whichever way it faces. The rescue is the
  one there always was (`fgtr_rescue_now`): the last waypoint reached, or
  up to six before it, on the centre line, at rest.
- **Only the player's car** reads any of it: the rivals reach waypoints by
  their baked stations (`lines_bake.py`: the layout's reach before each
  waypoint, `cl.reach`).
- **What a strict layout costs a clumsy driver.** A car that runs wide of
  the cones by more than 12 texels for four seconds is fetched back to where
  it left, even if it was trying to return; the banner gives it two
  seconds' warning. Braking brings it back inside in time.
- **Measured** (`tests/test_fgt_newtracks.py`, race ticks between the same
  two waypoints from the same speed): the Turnpad's infield 736 against the
  tidy line's 378; the Slalom straight through 956 against 416; Tower
  Corner's chord 544 against 266; Hangar Row 657 against 368; the Threshold
  over the grass 663 against 350; the cargo box and the apron (their
  infields are walls) 1,310 against 420 and 1,473 against 520. A lap driven
  40 texels wide of the centre line on either side reaches every waypoint
  and is never more than half a second without one.
- **A known gap, kept by the spec's numbers:** the reach is 12 texels beyond
  the cones, and a cone costs a sixteenth of the car's speed — about a third
  of a tick each at racing speed. A line that shaves a corner THROUGH the
  inside cones, inside the reach, counts, and the scripted probes could not
  show it slower than the best line that stays inside them (they follow the
  centre line and cannot find that line). The two knobs are the scrub
  (`fgt_cones.asm`, one shift) and the 12 (`trackgeom.REACH_PAD`).

### 3.4 Cones (new tracks: RUNWAY 27)

`engine/features/fgt_floor/fgt_cones.asm` (far code but for the VBlank's 28
bytes); the file's head is the long form.

- **On the floor.** A cone is one map cell whose tile's surface is
  `SURF_CONE` (9). The converter (`tracks_convert.py`) names the layout's
  plain tile (the one drawn wholly in `slab_plain*` materials: `cone_report`,
  the art lane's) and marks every road cell that touches a cone with a copy
  of its tile whose surface is `SURF_CNEAR` (10: `mark_cone_near`, 18 extra
  tile ids on the airport). Both fold to road in `fgtr_surface`, for every
  car: a cone is never anything but road to physics, sound or dust, knocked
  or standing; rivals drive through them (their lines are baked clear of
  them: a cone is an edge of a line's room).
- **The knock** (the player's car, once a race tick, after its step).
  `fgtr_surface` leaves the floor's own code under the car in `US_SRAW`;
  only when that is 9 or 10 are the two points 5 texels to the car's left
  and right read (its heading's nearest sixteenth; the centre's own cell is
  already known). A point on a cone cell that is not on the list knocks it:
  the cell goes on the list (16 cells), its map word in VRAM is queued to be
  rewritten as the plain tile, the car loses a quarter of its speed, a
  cone tumbles away beside the car (the effects' fourth type: the sheet's
  CONE cells) and `car_contact` sounds (under the impact sounds' gap). A car
  under 3.25 texels a tick reads the side points every other tick.
- **The pokes.** A queue of eight (map word, tile); the tick hands the
  VBlank two at most, and `fgtn_nmi` (ROM0, after the streamer's drains)
  writes them: the cell is plain in VRAM by the frame after the knock.
- **Standing again.** A cell stays on the list while it is INSIDE the
  stream window (64 tiles either way of its centre). On the tick after the
  window has moved every entry is looked at, and one whose cell has left it
  is dropped with no poke: its map word holds the cell the streamer brought
  in 128 tiles away, and the cone comes back from ROM with its row or
  column. A full list gives a new knock the oldest entry within 48 tiles of
  the centre (its own tile is poked back: that cone stands again); if every
  entry is nearer the edge, the new cone is not knocked. So a cell is plain
  in the picture while, and only while, the kernel holds it knocked — held
  on the emulator against the WHOLE 128 x 128 map, no rim, every frame of a
  careless drive and of a driven lap that leaves knocked cones behind west,
  east, north and south (`test_the_map_and_the_list_never_disagree…`,
  `test_a_knocked_cone_left_behind_in_every_direction…`). (Phase 1 put a
  cone back while its cell was still inside the window, 56 tiles off: a
  poke queued from a race tick lands after that frame's stream slices, and
  one for a cell on the trailing edge landed on the map word the entering
  column had just taken — a cone 128 tiles on where the floor has none.
  Audit-1 F1. The rule that binds anything else that pokes the map: **a
  map-cell poke queued from a race tick lands after that frame's stream
  slices.**) The streamer is not touched.
- **What a knock costs: three sixteenths of the car's speed** (`FGTN_SCRUB`
  3 + `FGTN_SCRUB2` 4: speed >> 3 + speed >> 4; phase 3a — it was a quarter
  in phase 2, which the owner found too harsh for "cones you can run over",
  and a sixteenth in phase 1, which the engine gave back in a tick or two).
  The floor carries the rest: since phase 3a the apex of every corner is two
  rows of cones deep (`art/fgt/tracks/airport_cones.py`: a second chain one
  lattice step behind the first round the inside of every arc, 24 texels
  past each end, only on concrete paved all round; 1,251 cones). Measured
  with every probe line meeting the corner whole (`tests/test_fgt_newtracks.py
  test_no_line_through_the_cones_beats_the_best_line_that_touches_none`, 16
  cases): no line through three or more cones beats the best clean line at
  any corner, for the class car or the fastest car; a GRAZE of a single apex
  cone still pays 2-7 ticks at five (car, corner) pairs — at 1/4 three of
  them still pay, so the scrub is not the lever there; the floor is (open:
  make a graze meet two cones, or stand the apex cones where the best clean
  line runs). 1/8 pays wherever 3/16 does.
- **Can a wall of cones be crossed without a knock?** `tools/fgt/
  cone_check.py` restates the rule and crosses every link of the layout's
  cones (two that touch, or stand a cell apart along a row or a column) at
  48 headings, 11 places, 8 phases of the step and speeds to 6.5 texels a
  tick (the top speed is 6.225): 0 missed of 41 million on the airport.
  (Diagonal neighbours leak; the art lane's lattice has none.)
- **What a tick pays** (`make forge_gt_coneprof`, `tools/fgt/cone_cost.py`:
  line-and-dot stamps either side of the one far call, a stamp's own cost
  taken off; master clocks, 1,364 a line; 3,000 driven ticks of event 6, 600
  of event 0). A layout with no cones: 160 at the median (the call and one
  flag test). RUNWAY 27 with nothing on the list, nothing queued and no cone
  under the car: 348 (0.26 line, some 54 cycles). The list in use: 940
  (0.69 line). On or beside a cone: 3,612 at the median, 5,824 at the most
  (2.6 / 4.3 lines). A knock: 7,728 / 9,740 (5.7 / 7.1 lines). Rivals pay
  nothing. The whole-race frame scans with these in (NTSC 237 of 262
  lines, PAL 270 and HARD 288 of 312, none dropped): `docs/fgt/HANDOFF.md` §6.
- **After a rescue** on this layout the floor is uploaded again at black
  and the list, the queue and the staged pokes are emptied with it
  (`fgtn_arm`, from `fgt_water.asm`): §3.6.

### 3.5 Road physics profiles (new tracks: SEVEN ARCHES, ICE MIRROR)

A LAYOUT has a road physics profile — tarmac, cobble or ice
(`track_defs` `physics`; the layout's record) — applied to every car at the
race's arm, in far code, and costing the tick nothing but an absolute read
where it had an immediate. `tools/fgt/gen_game_data.py` `PROFILE` is the
source; `fgt_prof_tab` (fgt_race.asm) the fourteen words a profile is in
the ROM; `US_PHYS` the copy the race reads.

| | lateral grip a_lat(g) | pull | brakes | nose's lead (hold = free) | back | a slide's most | sound and spray |
|---|---|---|---|---|---|---|---|
| tarmac | 0.030 + 0.0022 g | 8/8 | 8/8 | 4° | 1.5°/tick | 28° | squeal 1° past the hold |
| cobble | 0.0117 + 0.0027 g | 7/8 | 6/8 | 7° | 1.5°/tick | 28° | the same; the kerb's rumble every 20 ticks on the road |
| ice | 0.0025 + 0.0019 g | 4/8 | 3/8 | 45° | 2.5°/tick | 45° | no squeal; the white puff from 10° of slip, and on the snow |

- **What the arm does** (`fgtr_prof`, `fgtr_stats`): a car's GRIP level
  picks its row from the profile's own grip table (two more 16 x 32 tables
  in `fgt_stats`) and its pace scale from the profile's row; accel0 and the
  launch's traction cap are taken at the pull's eighths before its
  acceleration row is built; its brake word and the followers' braking
  (`US_LNDEC`) at the brakes' eighths. `fgtr_grip` reads hold, back, free
  and max from `US_PHYS`; the sound and the effects read the slip that
  squeals, the slip that smokes and what the run-off throws.
- **Ice.** The nose may lead the direction of travel by 45 degrees for no
  speed; the direction of travel comes round only as fast as the ice lets
  it (at 210 km/h, after 12 ticks of stick: tarmac has caught the nose in 5
  ticks, ice in 37). `back` is larger than any car's steering rate, so a
  held stick cannot wind the nose past 45: the car never spins. (The spec's
  draft had 0.5 a tick; under it a held stick added steer − grip − back a
  tick without end.) The snow shoulders are SAND.
- **The numbers are not the spec's draft.** With the draft's tables a
  tyre part was worth 1.06 times its tarmac lap time on SEVEN ARCHES and
  1.29 times on ICE MIRROR; the owner's rule is 1.3 and 2. With these:
  1.97 and 2.55 (the handoff's §6.2 has the laps). The cobble is 70 % of
  tarmac's grip at GRIP 8 (the event's class car), the ice 37 %.
- **The Python mirrors** carry the same record: `tests/fgt_model.py`
  `Rows(profile=)` agrees with the ROM tick for tick on both (the tuning
  test's exercise from each circuit's grid: `test_every_tick_on_cobble_and_
  ice_follows_the_model`); the converter's path speeds and the rivals'
  lines are baked for the reference car ON that road (`trackgeom.
  ref_scale`); `field_design`, `rec_seeds`, `lines_model` and the scripted
  drivers' level poke resolve a car's rows for the layout's profile.
- A profile's layout has no dirt (the dirt row is tarmac's own; the
  definitions test holds it).

### 3.6 Water, and the rescue that reseeds (new tracks: GREYWALL DAM, RUNWAY 27)

`engine/features/fgt_floor/fgt_water.asm` (far code but for a gate of seven
bytes at `fgtr_rescue_now`'s head and two thunks).

- **Water** is the floor's own code 8 (`SURF_WATER`); every car's physics
  reads it as road (`fgtr_surface` folds it). When the centre of the
  PLAYER's car is on it (`US_SRAW`, read in the player's own tick right
  after its step) the fish-out begins: two white puffs and a thump, the car
  stands; seven ticks down to brightness 1; at black the car is put at its
  last waypoint not ahead of it (the rescue's own rule and code), the
  camera behind it, the floor's 128 x 128 window uploaded again round the
  new place under forced blank with the NMI masked and HDMA off
  (`scene_mgr`'s `sm_dark_on_far` / `_off_far`: it owns the brightness and
  the NMI's enable), the streamer armed on it, the cones' list emptied;
  eight ticks back up; held at rest (no throttle) to tick 120, then
  released. Measured against a clean pass at five places: 3.22 to 3.75 s
  (the spec's 60-tick recovery: 2.05 to 2.8). The black tick is one frame
  longer than a frame.
- **The same serves every rescue of the player's car on a layout whose
  flags say strict or water** — stuck, OFF COURSE's four seconds, SELECT:
  the gate starts the fade and the rescue itself happens at black. A
  strict-gate rescue can carry the car 70 tiles across open concrete; the
  streamer, sliding its window there slice by slice, showed wrong floor for
  half a second and left wrong cells for good if the car drove back
  (audit-1 F2). Now not one cell of the window is stale on the first lit
  frame. On every other layout the gate says "now" and a rescue is what it
  always was.
- **A rival is never on water**: it runs along its baked line; a way round
  is refused where the floor across from it is water (`fgtl_froad`), and a
  shove moves it a bounded way and it eases back to its line — never
  stopped, never teleported, no place given away
  (`test_a_rival_shoved_toward_the_water_eases_back_to_its_line`: the
  player's car put alongside on the causeway and steered into it). No rival
  reads the floor for this.
- **No fish-out after the flag** (phase 3a, audit p2 G3): the car driving
  itself home under the FINISH banner went into the reservoir once — a fade
  to black at the moment of victory and a lost NMI. `fgtw_tick` starts no
  new sequence once `US_PHASE` is 2 or more.
- **Water-side corners carry a margin** in the path's advised speed
  (`tracks_convert.py` `WATER_MARGIN` 0.85 of the reference grip where water
  lies across the floor within the road's half width + 24 texels and the line
  is under the 6.0 cap): a car following the line at its advised speed ran
  wide over the kerb into the water at waypoints 25, 108..110 and 148. 122 of
  the dam's 197 advised speeds are 4-8 % lower; no other layout changes.
  (`test_the_run_home_after_the_flag_stays_on_the_road`.)
- **The shimmer** (phase 3a): the materials named `water_hi1` / `water_hi2`
  (their palette slots exported BY NAME: `FGT_TRACK<t>_SHIM`) swap every 16
  race ticks; the race NMI stub's tail writes the four CGRAM bytes (26 B of
  ROM0); water layouts only (`test_the_dams_water_shimmers_and_nothing_else_moves`).
- **START in the fade is not taken** (phase 3a, audit p2 W1): `fgpm_tick_far`
  refuses START while `US_FISH` is non-zero — the pause panel used to stand
  on a dimmed or, on the black tick, a forced-blank screen
  (`test_start_in_the_fade_never_pauses_on_a_dark_picture`).
- **`frame_scan.py` tells the fade's black tick from an overrun** (audit p2
  G1): a frame not counted on the tick that took the sequence through black
  is a designed blank, listed apart; "dropped" is only an overrun.

### 3.6a The streamer stages over its own window (phase 3a, audit p2 T1)

`fgt_stream.asm` walks the window's staged-through centre (`ST_LAST_*`)
toward the camera's (`ST_CAM_*`) a tile at a time, rows first, at most
`US_SMAX` slices an axis. Each entering row used to be staged over the
CAMERA's columns and each column over the camera's rows. On a frame that
stages only some slices (the rescue's ease: one an axis; `FGTS_ONE`: a PAL
two-tick or a late frame) the camera ran ahead of the window on the lagging
axis, so the row's span went one tile past the window and wrote the window's
trailing corner with the tile 128 cells on — usually gone a frame later, but
kept if the window then stepped back on that axis (the audit drove to it: on
screen 162 frames), and in a race on NTSC as runs of 8 frames, 1-15 wrong
cells (ROOKIE CUP 3's whole-race A/B). Now each slice is staged over the
window itself (`ST_LAST_TX` for a row's columns, `ST_LAST_TY` for a column's
rows): two operands, the same size, no new work. Rows are staged before the
column walk and the VBlank drains rows before columns, so a row's cell in a
column entering the same frame is overwritten by that column: the map equals
the window every frame (`test_the_stream_window_holds_every_cell_of_itself_while_it_catches_up`;
the whole 128x128 map every frame on all twelve layouts, both consoles,
0 wrong — HANDOFF §6.3).

### 3.7 The minimap's scale

A car's dot is at ((x − ox) · m >> 8, (y − oy) · m >> 8) on the HUD's 48 x
48 map (`fgth_dot`, far code; `US_MMUL` / `US_MMOX` / `US_MMOY` from the
layout's record). The first circuits and layout 11 are (3, 0, 0): the whole
4,096-texel world, as it always was, their minimap tiles byte for byte. A
new circuit is drawn as large as fits (`tracks_convert.mini_params`: MAPLE
KNOT x 6 — its legs were under 3 px apart — ICE MIRROR x 5, the others x 4).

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
| **Max modes** (the rivals at MAX 9X: corner pace and top speed × 1.9, pull and braking × 3.61, top speed held at 2,047) | whole races, NTSC, a maxed AEGIR LM with the pure-pursuit driver: PRO TROPHY 1 (SUNSET BAY, 4 laps) 9,531 frames, worst **229 of 262**, none dropped, every rival home, rival speeds to 2,039; PRO TROPHY 3 (NEON HARBOR, 4 laps, every rival held at the limit) 20,822 frames, worst **226 of 262**, none dropped, every rival home. The race tick's own change is one absolute load for an immediate (the braking constant, +1 cycle a braking follower tick); the rest is at the arm | `tests/test_forge_gt_max_modes.py` |
| **Lap times** (the split stored on the player's line tick by a far call, `fgtr_lap_far`; ROM `bf3b1aa2`) | STREET CUP 2 (RED MESA, three laps) through the run home, frame by frame: worst NTSC **225 of 262**, PAL **266 of 312**, none dropped; the four line-crossing frames (the start's and three laps') NTSC 193 / 147 / 120 / 128 against at most 212 / 162 / 152 / 163 in the 30 frames either side, PAL 239 / 195 / 126 / 115 against 247 / 203 / 195 / 214 — the call is lost in the frame's own variation. `frame_scan.py`: WORLD GP 1 PAL **280 of 312**, GRAND FINAL with the pack driver NTSC **228 of 262** — the int3 integration's worsts exactly; after the flag 219 / 168; none dropped. ROM0 2,509 → 2,467 B free (the wide RESULTS list box in `menu_load`, the far calls); FARCODE 5,480 → 6,512 B | `test_the_lap_hook_costs_no_frame_on_either_console` (`tests/fgt_laps_probe.py`); `tools/fgt/frame_scan.py 9` (PAL), `11 --noline` (NTSC) |
| PAL: frames that overran, 7 s from the start, full grid | 0 | same |
| PAL ÷ NTSC distance covered in 5 real seconds of throttle | within 1.5 % of 1.0 (asserted); the tick counts and the distance are identical | same |
| PAL ÷ NTSC heading turned in 2 real seconds of lock | within 3 % | same |
| Start lights, real time | 3.33 s on both | same |
| The race's VBlank work | ends by line 254 (VBlank is lines 225..261) over 2,400 frames each of three events, with a rescue every 400 | profiling build, `tools/fgt/vblank_probe.py` (a stamp at the hook's exit) |
| (units seat) The SPARRA RS's seat test and writes in VBlank | int18 against this build, the same input, frame by frame. The race is ROOKIE CUP 2 (three SPARRAs, mph and km/h) and ROOKIE CUP 1, 2,400 frames each with the vblank probe's driver and a rescue every 400 frames. The hook's exit is 1.4–1.5 lines later on average and 3 at most. The worst exit is line 256, against 253 before (VBlank is 225..261). The main loop's worst end is 241 of 262 lines, against 240. The main-thread tick is unchanged. | the profiling builds of both trees; scratch `measure_vblank.py` (vblank_probe's drive, both stamps recorded per frame) |
| (driver arms) The SPARRA RS's frame set chosen per draw | `fgtc_tick` with and without the choice, the same tree, line-and-dot stamps: ROOKIE CUP 2 (three SPARRAs), 900 frames a unit, the player steering both ways — +309 master clocks a tick on average with mph, +385 with km/h (0.23 / 0.28 of a line), +1,028 / +1,156 at the dearest tick; the turntable's `fgsh_tick` +192 / +201 (0.15 of a line). The VBlank hook does no seat work any more (int19's palette swap is gone) | scratch builds (`FGT_CARPROF` stamps, `FGT_NOSEAT`), not in the tree; the record in design.md §2.2 |
| Uninitialised memory read | none on the paths walked: power-on → title → every menu page with and without a car → 7 s of racing | `test_forge_gt_frontend.py` — a path test, not a proof for paths it does not walk |
| ROM tick-for-tick against the Python driving model | exact, 10 car/part sets × ~390 ticks | `test_forge_gt_tuning.py` |
| Where the event's own stock car finishes, driven by a script (`field_sweep.py --laps`: follows the converter's line, brakes for its advised speeds, pulls out to pass on the side of the road the other car is not on; no parts) | the baked-lines rollout's final build: **2nd on all twelve**, the leader 0.3–1.3 s ahead at the flag, at most 1 % of a race off the road, no rescues. The bracket (`brake`, `late`, `late3`: later braking, more corner speed) wins six (ROOKIE CUP 3, STREET CUP 1, PRO TROPHY 1–3, the GRAND FINAL) by 0.15–3.6 s; the pack driver (never pulls out) is on the podium in all twelve. Every rival's own pace (`--parked`): every grid in its pace order, each car 0.6 s a lap or more quicker than the one behind, within 0.07 s of `lines_model.py`, no rival eased. The table is §1.2 "The field"; the earlier rounds' numbers (round 3, audit-7) are in the audit records | `tools/fgt/field_sweep.py --laps`, `--parked`; `test_every_field_is_on_the_grid_in_its_measured_pace_order`, `test_a_parked_run_is_uneased`; `docs/audit/forge_gt-lines-impl.md` §4 |
| **The baked-lines rollout's final build: whole races, frame by frame** (`frame_scan.py`, all twelve events, the sweep's driver and the pack driver, NTSC and PAL, lights to flag and on through the run home) | worst frame before the flag NTSC **239 of 262 (91.2 %)** (WORLD GP 2, pack), PAL **288 of 312 (92.3 %)** (ROOKIE CUP 3, pack); after the flag 181 and 234; none dropped in 48 races. The race's first frames from the menu's A (`--setup`, six circuits): worst 106 of 262 and 122 of 312. The frames after a SELECT rescue (two circuits): 173 of 262 and 210 of 312 | `tools/fgt/frame_scan.py`, `tools/fgt/rescue_load.py`; the table per event is `docs/audit/forge_gt-lines-impl.md` §6 |
| **After remediation-1** (the same 48 whole races, scratch `races.py`, every frame; and the start with the player driving into the merging field, B + LEFT / RIGHT held from the green, PINE RIDGE and WORLD GP 2, the PAL frame phase poked 0–4) | whole races: worst before the flag NTSC **240 of 262 (91.6 %)** (WORLD GP 2, pack), PAL **289 of 312 (92.6 %)** (ROOKIE CUP 3, pack); after the flag 189 and 229; none dropped. The start into the merging field: **PAL 293 of 312 (93.9 %)** (PINE RIDGE, car 2, B + LEFT, frame phase 2; and the region probe's B + LEFT with SELECTs, the same 293), NTSC 238 of 262; none dropped | scratch `races.py`, `fscan.py`, `e6_region.py`; `docs/audit/forge_gt-lines-remediation-1.md` §4 |
| What the five rivals cost a tick (the baked lines) | profiling build, whole races of STREET CUP 3 and GRAND FINAL, both drivers, both consoles: mean 29.8–33.0 lines, 99th centile 48–52 (the old steering AI: 49.6–50.0 and 53–54; the spike on one circuit 30.4–32.7 and 46–50); the race tick with sound mean 55.5–62.9 lines. The dearest race tick is the START: 1.4–2.3 s after the green, all five rivals mid-merge from lane to line — 105 lines NTSC (the rivals 80–81 of it; PAL two-tick frames 155–161); mid-race 85 (the rivals 62: all five stepping a station on one tick), against the old AI's 79–82. (The rollout's record had "183 NTSC / 119 PAL" as the rivals' worst tick: a stale pair of stamps on the race's first frame, not a tick — audit-1 A1-10; `rival_cost.py` now drops stamps outside the frame's own race-tick window.) After remediation-1 (the level / converging check, the pass feasibility test): STREET CUP 3 sweep NTSC mean 32.2, worst 81 at race tick 339 | `tools/fgt/rival_cost.py`, scratch `prof_probe.py` on the profiling build (`FGT_DEFS="-D FGT_PROFILE"`); `docs/audit/forge_gt-lines-remediation-1.md` §4 |
| A rival where its line's bytes say | every tick of 12 s on all six circuits, exactly; a rival's clear lap against `lines_model.py`'s arithmetic: within 0.07 s (parked runs), to the hundredth in `lines_watch.py` | `test_rivals_drive_exactly_where_their_lines_are`; the parked runs |
| **Round 4** (the grid by the last finish, the rocket start, HARD, NEON HARBOR all out; ROM `44bfb025`) | NORMAL: ten of twelve sweep races the base ROM's to the tick (place, every car's laps, the flags; NEON HARBOR's two changed by design); HARD: the stock car with the sweep's driver off the podium on all twelve, the class car with six cheap parts first on ten; frame scans of NEON HARBOR, RED MESA and SAKURA RING, both drivers, NORMAL and HARD, NTSC and PAL (24 races): worst NTSC 226 of 262 (86.3 %), PAL 288 of 312 (92.3 %), none dropped | `docs/audit/forge_gt-round4-race-impl.md` §2–§6 |
| **Camera d** (§2.1; the frame-time work §2.3) | all twelve events, whole races through the run home, the pack driver (`frame_scan.py --noline`, PAL also `--two-ticks-home`): PAL worst **289 of 312** (WORLD GP 1; int20 295, WORLD GP 2), NTSC worst **241 of 262** (STREET CUP 3; int20 244); none dropped on either console. Before the work: 307 PAL (WORLD GP 1), 257 NTSC (STREET CUP 2). The floor against the world every 4th frame on every event (PAL): no stale or wrapped tile | HANDOFF §3 "camera d" (the table) |
| **The revisits** (each revisit its own world; four in FastROM, SUNSET BAY's and NEON HARBOR's in slow lanes: §3.2) | the six revisit events, whole races through the run home, PAL, every frame after the flag a two-tick one (`frame_scan.py --two-ticks-home`; `--noline` the pack driver): PRO TROPHY 1 285, PRO TROPHY 2 (pack) 280, PRO TROPHY 3 293 (with its world in a slow lane and in a fast one alike: the pack's work), WORLD GP 1 289, WORLD GP 2 (pack) **296 of 312 (94.9 %)** — one two-tick frame 29 s in, the next 281 — GRAND FINAL (pack) 279; with the pack driver on the final ROM also PRO TROPHY 3 290 and WORLD GP 1 290; after the flag 227–242; none dropped | `tools/fgt/frame_scan.py`; `docs/audit/forge_gt-phase2-balance.md` §7 "revisits" |
| **The seam haze** (playtest 1: CGADSUB + red on one channel, one more HDMA byte a line; §2.1) | all twelve events HARD, whole races through the run home, the pack driver (`newtracks_budget.py` 6..10, `frame_scan.py --hard --noline` the rest), on `d93f4b41` (the published `af83853c` differs from it only in the gradient blob's data): PAL worst **291 of 312** (ICE MIRROR; 289 before), the others 258–282 (each +0..+2); NTSC worst **238 of 262**; after the flag PAL 238–260, NTSC 176–211; none dropped on either console. VBlank work ends by line 255 (profiling build, ICE MIRROR and MAPLE KNOT NTSC), as before: HDMA does not run in VBlank | `docs/fgt/newtracks_budget.json` (`--check`), HANDOFF §6.4 |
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
| `test_forge_gt_frontend.py` (46) | the image; title upload against the art files; the title car's nose decoded from VRAM equal to the checked-in art and free of dither (the composite-proof hood); the prompt's blink in VRAM; START in the first second after power-on; dealer, garage (use; sell, asked twice; the only car refused; a full garage's refusal) and tune shop through refusals and purchases, with and without a car; panel text inside its panels; stat bars decoded from the panel map, with gain and loss previews; the turntable's 33 showroom frames against the artist's strips, inside the frame at every angle, on the garage, dealer and tune-shop pages; no sprite left over after a race; battery kept, tampered and virgin; **three careers in three slots of cartridge RAM**, independent byte for byte across power cycles, erased only on a second press, and (tuning phase 1) a slot of the previous save format read as NEW GAME and overwritten in the current one on the first save; the bars' ceiling ticks and closed segments; the initials set the era's way (up / down the letter, left / right the position, read off the text layer with the chevrons), repeating when held, and written to the battery only on START; left / right on OPTIONS choosing once when held; the options byte in cartridge RAM and the tune shop's names in each spelling; parts bought last-first with the levels the catalogue says; the new pages' text inside the panels; no uninitialised read on the paths walked (now through DRIVERS, NEW DRIVER and OPTIONS); round 4: **every weight on the dealer, tune shop and garage in kg and in lb** against the catalogue converted by the pound's definition, the preview's after-figure the garage's; **the title's code** — the fanfare on the DSP's effect voices, the gold line in VRAM, one career opened in cartridge RAM (every event, 5,000,000 CR, the dearest car bought, a power cycle), and a partial, wrong, random or menu-side entry opening nothing; **the title's effects** — the sweep's screenshot pixels exactly the logo's letters inside two bands at one position, 3 px a frame further each frame, the effect tiles and palettes in VRAM / CGRAM the tool's files; the glints' OAM runs centred on the headlights found in the picture; the glow's OAM with the prompt and its CGRAM wave; the title's frame cost (US_LOAD_V), no frame missed; (units seat; driver arms) the SPARRA RS's driver on the DEALER turntable on the units' side through two turns, mph and km/h (every intact frame: the sprites' flip the slot's frame's, SH_HAVE's frame set the one the units and the flip call for, the slot's tiles that set's art, the palette the model's own; screenshot pixels from behind, a three-quarter view and the mirrored three-quarter: the helmet and gloves lamp white, no lamp white in the empty seat, from behind the helmet on the units' side), and SPEED changed on OPTIONS moving him on HOME's turntable |
| `test_forge_gt_race_view.py` (30) | the Mode 7 map against the world file through forward / reverse / idle; **screenshot pixels of the floor band against a model built from the camera, the world, the tile set, the colours in CGRAM and the haze** on three circuits; the floor palette in CGRAM and the floor tiles in VRAM against the files (which is what makes those colours the files'); the floor texel under the player's car against its world position; the fade-in on the grid the race starts from; sky tiles and the panorama's measured parallax; every car's OAM box against the pinhole projection of its world position, and the angle it is drawn from; car slots against ROM frames; wheel-spoke and brake-lamp colours in CGRAM against each car's speed and pedals (and frozen in a pause); HUD text; the badge against a running order computed from positions alone — right when the player is clear, always on screen, at most four changes a second, never stale; digits, rev bar, lights sequence; the digits in mph (km/h × 159 / 256) with the MPH label and the gear's digit beside the rev bar, in both units; the corner arrow staying up through a change of grade; minimap and dots; (units seat; driver arms: two frame sets) the SPARRA RS's driver on the units' side, mph and km/h, driven astern and turning both ways (a mirrored frame): the frame id's set the one the units and the flip call for and VRAM that set's ROM frame, OAM flips, screenshot pixels where the two sets' art puts the seats (the helmet and the gloves lamp white, no lamp white in the empty seat), from behind the helmet wholly on the units' side of the centre line, and his gloves seen beside him; every SPARRA on the road (player and two rivals in two paints, four or more size grades, both flips) drawing the set its own frame's flip calls for, from the ROM, no other model naming set R, and no car's palette repainted; the cars' sprites staying in their OAM block (52..87) |
| `test_forge_gt_tuning.py` (22) | the ROM against the Python model tick for tick for ten car/part sets; a falsification test (each stat, two levels off, must be detected); and the outcomes a player sees — sprint, top speed read off the HUD, stopping distance, a held d-pad as an arc that scrubs nothing, braking into a corner without a slide, the handbrake's slide and its recovery, cornering grip, nose response, sector time; manual gears — each gear to its limiter and no further, one press one gear, a high gear labouring from rest, a low gear holding the car back, and an automatic career deaf to the shoulder buttons |
| `test_forge_gt_tuning_shop.py` (16) | tuning phase 1 and its remediation: per class, the shop's rows — its class's list, then the next class's greyed, nothing below, wrapping at the end — (text palette dim exactly when the class cannot take the part), the detail line (NOT FOR CLASS x / A: BUY), the FITS caption, the part's picture (the works parts' from the badges' sheet) and the four class badges in OAM, their tiles in VRAM against the ROM, the tags' palettes in CGRAM against the ROM, the screenshot's pixels; a part the class cannot take refused (career and battery unchanged); **every part bought alone through the shop on a stock car of its class raises US_LV and the bars by its whole line** (audit-1 A1-3: a part zeroed in the ROM turns it red); a car full of parts at its ceilings in US_LV, the garage's bars and the race's orders, the last part's preview its whole line; the NO GAIN guard (ceilings patched in the console's ROM memory: shown, no power/weight gain, refused); the dealer's badge for all eight cars and the bars' ticks at their ceilings; the garage's badge following the car shown; (nit) every row, one car a class, km/h and mph: the "becomes" arrow (glyph 126) in column 12 and green, the new time after it, cell 17 blank before BRK (BG3 map in VRAM), the arrow's CHR against font.png and its screenshot pixels against CGRAM |
| `test_forge_gt_race_rules.py` (22) | two whole races (podium / off it): events once and in order, lap readout, banners against the sheet, zero overrun frames, no opaque sprite pixel dropped on an over-full line, the music fading at the flag and on CONTINUE, results page, prize by place, unlock, battery; rivals leave the grid forward; line-wiggling scores no lap; a cut line is found again; wrong way; pause; the race clock's cap; barriers are solid; the start line and painted run-off drive as road; a car held against a barrier is rescued without gaining ground, and SELECT does the same on the grid and at speed; grass caps speed; the PPU's sliver-drop order; the quick cars hold the inside and the slow ones go wide (positions against the converter's path through the bends, from the twentieth second of a race: every car on a line outside every car on the next line in); every field's grid in its pace order, each car more than 0.1 s a lap quicker than the one behind it, measured on the emulator with the player parked (all twelve events); a parked run is uneased (no rival's CF_TGTE ever under its CF_TGT in those runs — audit-8 A8-3 b); the catch-up slows only a rival far ahead, by its rates (the kernel's target against the pace the blob's own bytes give, eased by the band's rate; the speed never over it but while coming down at the kernel's own rate), and never brakes it on a straight; the first event is a podium for its own stock car (a whole race); a manual box labouring on open grass is not rescued |
| `test_forge_gt_pause_menu.py` (10) | (int8; the glass panel: nit) the pause menu through the pad: HOME's list panel read as the front end drew it (BG2 map, panel CHR and CGRAM in VRAM, its picture) against the pause panel as the race draws it — every cell's OBJ tile in VRAM under the sprite OAM puts there, the OBJ palette's colours, the corners' and edges' screenshot pixels — its three labels, cursor and colour sets read from the BG3 map, the gold cursor's screenshot pixels, one screenshot per highlighted option, no sprite pixel dropped under it; after RESUME the lights' cell it borrows, the HUD's tiles, the text CHR and surface and CGRAM as before (on the grid all of the OBJ tiles, CGRAM and the surface byte-identical, the red lights' cell too, the countdown's green fetched again; in the lights' first second the green back in the VBlank the gantries are); a pause on the grid holds the countdown under the PAUSE banner on the panel's edge; RESTART RACE from the final lap: the grid again (countdown, clock nought, LAP 1/n, the lights, the OBJ tiles, CGRAM and text as the first grid had them), cartridge RAM byte-identical with no write counted, the career unchanged, then the restarted race's finish paid once and the slot written once; a restarted race (HARD) identical frame for frame to a fresh one under the same pad; EXIT TO MENU to EVENTS with the career and battery untouched, the menu's song, the panel's CGRAM as the front end left it, then a race run normally; a DEBUG session's exit and restart touching nothing; ten restarts on the grid with the same stack pointer, race state and audio globals each time; the menu's move sound on an effect channel, no engine under the menu, nothing of the race left playing after a restart or an exit; paused on the very tick that would cross the line: no flag while paused, one after, paid and saved once |
| `test_forge_gt_orbit.py` (11) | (the finish orbit) one lap of ROOKIE CUP 1 recorded every frame of the hold: the camera's offset — one turn, monotonic, eased at both ends, steady in the middle, the chase heading again before RESULTS; **screenshot floor pixels at a quarter, a half and three quarters of the turn against the world through geometry.py's camera**; the Mode 7 map against the world every third orbit frame; the player's slot in VRAM against the ROM frame of the angle the camera sees it at, all 64 shown, its OAM flip; every sprite in its subsystem's OAM block, no line over 32 sprites, no opaque pixel dropped; no rival inside the 112-texel box in OAM (one put there at the flag, in the lens); the HUD's OAM and text map; the same race with US_ORBX gives the same cars, places, clock, finishing ticks and RESULTS page frame for frame (int22: and on PAL tick for tick, `tests/fgt_orbit_probe.py`); START skips to RESULTS with the flag's place and time; RESTART and EXIT (racing, and from a grid pause) and a DEBUG session's EXIT never orbit |
| `test_forge_gt_audio.py` (7) | music sounding in every scene; **which song is in the audio CPU's memory** on the title, in the menu and on each of the six circuits, against the export's own song data; the engine voice's pitch rising a semitone a rev step; pause silences the driver; the music fading with the screen on title → menu and menu → race, and holding through a menu page that reloads its backdrop; every circuit's song fading to under a tenth before another loads; the race hands the menu its song slice back — TAD's own transfer size 512 before the green, 64 after the flag, 512 on the menu's first frame (audit-8 A8-3 a) |
| `test_forge_gt_ending.py` (14) | the ending (§3 "The ending"): a GRAND FINAL won (forced home from the green: the race's own rules rank the cars) plays it — US_PAGE and the card's words in the BG3 tilemap in VRAM (initials, car, the time RESULTS was handed, the level), the CHAMPION mark on the battery with the win and the career believed, START card → podium → roll → HOME with the ending's OAM parked and the career byte for byte as RESULTS saved it, then a later race's CONTINUE to EVENTS (once per win), and no read of its own work RAM uninitialised; 2nd in the final and a win elsewhere go to EVENTS (the ending's page on no frame); the fireworks in OAM every frame of the podium at NORMAL, HARD, MAX and MAX 9X (the level's accessor's hook) — mean and peak rising, inside the claim, no stray sprite, every picture line ≤ 32 sprites / 34 slivers worked out from OAM — and the firework palettes in CGRAM against the generator; podium pixels against CGRAM (the "1"'s fill, firework stars' white-hot centres where nothing covers them, the backdrop darker than by day); the mark across a power cycle on DRIVERS and HOME (tilemap: one line, CHAMPION and the level, above the list panel in green — int17) and not lowered by a later HARD win; a DEBUG session's ending leaving all of cartridge RAM as it was and (int17) not one of its bytes written (the write counters); MAX 9X unskipped to HOME, every section run, the ending's tick counter stepping once a frame (no frame dropped); (int16) the unlock, and a GRAND FINAL won at MAX 3X through OPTIONS; (int17) one won at MAX 9X through OPTIONS, the hook never written — its prize, the mark 11, no unlock line, unskipped to HOME with every frame's tick, budget and fireworks, then NORMAL won with a far emptier sky |
| `test_forge_gt_engine_audio.py` (49) | (the int3 integration: the engine-send state written before it is read, from power-on — the detector asked at HOME with those bytes zeroed at power-on; and the parts cases no career can buy since tuning phase 1 — BISON V8 / GLACIER X4 with an exhaust, AEGIR LM with a turbo and an exhaust — kept as constructed cases, the bits poked) the engine voice, read from the S-DSP: its VxPITCH every frame a point of the car's own curve (from `engine_voices.py`, not the ROM's table) and exactly it once the revs hold, three cars; the sample each car and parts combination plays (eight cases: the part KINDS, a factory turbo); a lift-off bending the same voice through the pattern of the variant it plays (a factory turbo flutters stock), and a stock car not at all; the restart's GAIN rise; the countdown and the rocket squeal over the engine, and the engine back after the squeal; with two events holding both channels the engine waits for one to END (the driver's own channel state); the rivals — one near in its own family at its own curve's pitch for its speed (five families), fading with distance and dropping as it passes, two near as the pack, and an event (five kinds) taking the RIVALS' channel, playing out, the rivals fading back in; the rivals' voice at its curve's pitch from the first frame it is heard, at a start and at a fade back in; an event taking the rival's channel when the rival is on channel 9 and the engine on 8; and, over whole races (two races, a pause, the flag, the sting, the results) on both consoles against a control build that never sends the pitch nor plays the rivals: every music command sent in its frame and the sequence identical, nothing waiting behind ours, every music channel's NOTES the same (the driver's own note count and each note's position, instrument and pitch, each within a frame; every song load asked for on the same frame, only the loader's ready a frame apart), no event ever ended early by the engine or the rivals, the song tick rate the same on NTSC and PAL |
| `test_forge_gt_region.py` (13) | (units seat) a new career's unit per console — mph on NTSC, km/h on PAL (options byte in work RAM and the battery, the HUD label in VRAM, and a DEBUG career) — and a saved career keeping the other unit across a power cycle (`tests/fgt_units_probe.py`); NTSC and PAL probes compared in real seconds, full grid; the forty frames after a SELECT rescue in the pack, at eight moments, on each console; one press of the shifter at each of ten frame phases is one gear on both; a manual career's race tick for tick the same on both (every car's state and the gearbox, three 15 s races, one shifting through the gears) and the gear changing on the same ticks; WORLD GP 1's first 20 s scanned frame by frame on each console, none dropped and none over 95 %; a race's run home after the flag (ROOKIE CUP 3, one lap) to the scene's end on each console — on PAL every frame made a two-tick one — none dropped and none over 95 % |
| `test_forge_gt_lines.py` (33) | the rivals' baked lines: every line and lane on all six circuits on the floor's tarmac (patches counted as grass) as the kernel draws it from the ROM's bytes, and smooth; the INSIDE line slower through a fast bend than the centre line was (its own radius; 41 bends on four circuits); every rival placed every tick exactly where the blobs' bytes say (six circuits, 12 s each, the sweep's driver in the pack), and on the road while on its line; the start maneuver (off the grid on its lane, no move across the road before four stations past the line, onto its line in turn within 20 s, no contact — read from the kernel's own contact hold, CF_HIT; six circuits); a shoved rival eases back on an S-curve and keeps its speed (a straight and a bend); a rival put as far off its line as a push can leave it (up to 40 texels, four circuits, both sides) rejoins with no jump; passes on another line with no contact (the kernel's hold) and no wheel off the road, `US_PASSN` equal to the passes that got by (the slowed pole car of the GRAND FINAL); a rival held up never crawls and never gives way for more than 3 s; a race tick-for-tick the same on either console (two circuits); the baked-lines audit-2's constructions (`tests/fgt_lines_cases.py`): two rivals released level on meeting lines never grind (GRAND CIRCUIT, PINE RIDGE), a rival in a contact hold still follows the car ahead (its CF_FOL and speed through the hold), a reversed-pace grid sorts itself into its pace order in three laps (the quickest car by every car it started behind, lapping as it does alone; no contact, no wheel off the road, no long give-way or crawl), and a reversed grid with the sweep's driver in it has no contact, give-way or crawl; and (round 4's race remediation-2) the reversed-pace passing constructions — on RED MESA and GRAND CIRCUIT every rival 1.5 % quicker alone than a car it is stuck behind is by within two of that car's laps — and the let-by ones — on the GRAND FINAL and ROOKIE CUP 2 with the sweep's driver racing, only a quicker car asks, none gives up on one car twice, none lifts with the player's car just behind it; (int22) the GRAND FINAL's passing tests on GRAND CIRCUIT's first visit with the field a career raced there (`lines_watch.FIELD_ON`), the GRAND FINAL's own field raced on its own layout with the sweep's driver (no genuinely quicker rival stuck), and the designed passes made with the player's car racing in the field (WORLD GP 2 and PRO TROPHY 1, the stock and the ceiling car: each passer ahead at every crossing from the end of lap 3) |
| `test_forge_gt_round4.py` (31) | round 4: every car on the grid on the converter's slot for the last place (six SV_LAST values) and the badge's tiles saying it; the place a race ends in kept in the career and the battery and the next grid starting there; pole and mid-grid starts on six circuits, some with a rocket start (no two cars on one slot; no rival-rival contact from the kernel's hold; every rival onto its line, on the tarmac by CF_SURF and the floor, never put back, not stuck, round its lap); the rocket start's speed every tick against the driving model, inside / on the beep / on the green / before / after / twice / let go, NTSC and PAL tick for tick, and its squeal on an effect voice of the S-DSP from the cue's frame; a nailed start past the car beside within a second and two grid rows up on a plain one at two seconds (two circuits); NEON HARBOR's two events not won by the quickest car a new career brings (whole races); HARD's first event not won by the starting purse's quickest buy (its own test since tuning phase 1's remediation, A1-4) but won by an upgraded car (`xfail(strict=True)` until phase 2); each setting's field as the race resolved it against the catalogue, the catch-up switch, the easing; HARD's rescue hold and grass cap; the Dog-Leg flat out against braked; the start test also PRO TROPHY 2 on HARD from mid-grid, and the rivals' contact with the player's car asserted (10 ticks in 30 s at most) |
| `test_forge_gt_max_modes.py` (23) | (max modes) the next event opened by the level's rule — NORMAL a podium, HARD the top two, MAX and MAX 9X a win — read from SV_PROG / SV_BEST in work RAM and the battery after RESULTS, the race putting the player over the line in the place; prizes on MAX and MAX 9X (rounding up included) from the credits before and after, the EVENTS purse and the RESULTS line in VRAM; MAX 3X's car and part prices on screen and taken from the credits, the car's resale 60 % of what was paid, still so back on NORMAL, a car bought before the levels at the catalogue's 60 %; every rival's top speed, corner paces, AITOP and acceleration row and the followers' braking on MAX 5X and MAX 9X (the engine's limit holding every rival of PRO TROPHY 3) and on HARD against the arithmetic worked in Python; a whole race at MAX 9X: rival speeds under the limit, none stuck, (int17) every rival home under its own power (CF_PLACE read every frame), every floor check against the world map, no frame dropped; OPTIONS' left / right / A over all eleven levels and the battery across a power cycle; an old HARD career (the bit, the byte 0) read as HARD with HARD's field and NORMAL's braking; a DEBUG session at MAX writing nothing (int17: the write counters of every cartridge-RAM byte); OPTIONS at all eleven levels: the level's name on its row, the detail strip's text rows blank and no description anywhere on the page, the controls as on the other rows |
| `test_fgt_records.py` (40) | (int26) the course records, a table a level: 34 whole races driven on the pad, three emulators at a time (`fgt_records_probe.py`) — every level on three layouts (every layout covered), the player held just behind the leading rival so it is never eased, every rival's best flying lap (its line crossings and the race tick, read every frame) at or above the level's record as work RAM holds it at the green, which is the generated seed; the owner's case (SUNSET BAY, ROOKIE CUP 1, NORMAL, 2nd right behind the leader: no NEW COURSE RECORD, the board's NORMAL RECORD row, the tables unchanged — BG3 text map in VRAM, US_RES_REC, US_REC); a real record at HARD (written to HARD's table only with the career's initials, every other record of every level unchanged, the block in cartridge RAM after RESULTS' save, magic and checksum good, the old table's bytes never written); the migration on hand-built int20 / int25 batteries — old seeds only (a career named like a seed holder), two players at different levels (quicker kept at its level only, slower dropped), initials no career holds and two careers at different levels hold (NORMAL), an old HARD career (HARD) — work RAM's tables, nothing written from power-on to DRIVERS (the write counters), the careers byte for byte, the next save's block, a power cycle believing it; a good per-level block kept over the old table, a broken one rebuilt from it; a virgin battery's every-level seeds |
| `test_forge_gt_rubberband.py` (16) | (the rubber-band pass) the table's three rows (int22: HARD's on the all-out circuit) in the ROM's `fgt_stats` blob against the catalogue, and its rules (no easing in the first band, never less further ahead, HARD milder everywhere, the all-out row milder still and not none); with the player sat on the grid every rival's eased pace (CF_TGTE) at every station against its line's pace (CF_TGT) less the ROM row's easing for its gap, on NORMAL and HARD and HARD NEON HARBOR, every band met; on MAX no rival ever eased; whole races of the build meant to win (NORMAL ROOKIE CUP 2 and PRO TROPHY 1, HARD ROOKIE CUP 2) clean and with one scripted spin on lap 1 (3–5.5 s lost): won both ways; the target rows clean — the stock car 2nd with the leader ahead, the purse not winning HARD; the tail (rivals' crossings at the end of lap 1 and at the flag, the player far behind): every neighbour gap grows and ends at least 1 % of the race |
| `test_forge_gt_stopped.py` (14) | (the stopped-player pass) the player's car stopped on the circuit — on the racing line half-way down the longest straight (NEON HARBOR: in the Warehouse split's branch, where no car changes across the island), on it at the tightest bend's apex, across the road there, and crawling at a tenth of the quickest rival's pace — on ROOKIE CUP 2 and STREET CUP 1; and (int22) DRIVEN there by the pad and stopped, its waypoint and station the game's (ROOKIE CUP 1 at 30 % and 70 % round, 30 % between MIDDLE and INSIDE, 60 % outside every line; ROOKIE CUP 3 40 % between INSIDE and MIDDLE) — a whole race each: every rival's station against the player's car every frame, each time it comes up behind it (within 8 stations) by and home (four stations ahead, CF_PASS and CF_LAT 0) within 12 s (16 s the NEON crawl's queue); never a tick of contact with it or between rivals (the kernel's hold), never a wheel off the road, every rival home (CF_PLACE); the way round's swerve tiers against the cars' boxes on every heading (Python) |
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
- **The title's evening counts frames of picture, not the song.** It starts
  with the song and is as long as its loop, but never looks at it again. In
  the emulator the audio clock is exactly 32,000 Hz and the two stay together
  to the frame; at 32,040 Hz the song gains four to five frames a loop, about
  a second after 13 minutes on the title. Not corrected: nobody will see it
  (the audit's finding 4; the place to do it would be the loop's wrap).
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
  options screen, a paint shop for
  the player's car, lap records, named rivals. (The ending after the final
  is §3 "The ending".)
  RESULTS is a few lines of text. "Animated" models means rendered turns,
  palette-cycled wheels and brake lamps — not steering lock, roll or
  suspension travel.
