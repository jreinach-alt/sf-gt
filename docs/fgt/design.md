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
| Parts | twenty, in nine kinds (engine, turbo, exhaust, gearbox, tyres, suspension, brakes, weight, aero), bought in any order |
| Money | prize money by finishing place; a car sells back for 60 % of its price; three careers on battery RAM, each under its driver's initials |
| Rivals | five a race, chosen per event: a car (model, tune step, paint) and one of nine drivers, from an ace to a learner |
| Music | eleven original songs — title, menu, results, two stings and one for each circuit — and forty sound effects (Terrific Audio Driver) |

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
of a right-angle corner). Any car — a rival or the player — on the throttle
(and not the brake) and going nowhere for a second and a half is put back on
the racing line, at rest, facing along the circuit. "Going nowhere" is a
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

A part is a signed delta on the five levels (plus horsepower and kilograms
for the readout). Fitting WIDE WHEELS moves the car two GRIP rows up — and
the tune shop shows that as green segments on the stat bar before the money
is spent. No part needs another first: the twenty can be bought in any
order, parts of one kind add up, and a level stops at 15 — so a career can
spend on acceleration and top speed alone, or on tyres alone.

**Manual gears** (an option, kept with the career). The automatic box picks
the gear from the speed as 64ths of the car's top speed (second from 17,
third from 29, fourth from 41, fifth from 53). With manual chosen the gear is
the player's — R up, L down — and that table is only what the speed would
like: faster than the gear held reaches, the engine is on its limiter and
pulls nothing; in too high a gear it labours, its pull halved for each gear
too many (twice at most). There is no bonus for changing gear yourself; it
is there to be driven. A press is one gear on either console (§4).

### 1.2 What the rivals do

Each car starts from its own grid slot with the line's last waypoint behind
it, so nobody turns round at the lights. A rival aims two waypoints ahead —
not on the circuit's centre line but beside it, at its own line (below; the
cross product of its travel direction with the offset to the target is the
lateral miss; the turn is proportional, capped at its own steering row), and
holds the line's advised speed scaled to its own grip. It runs the same physics as
the player with its own stat rows, so a tuned rival is faster because its
car is. Cars push each other apart on contact and the two speeds meet in the
middle.

**Drivers.** A rival is a car and a driver, and a driver is two shares: how
much of the line's advised corner speed is taken, and how much of the car's
top speed is used.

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

**Lines.** The owner's second play-test: every rival drove the same strip of
road, so the pack stacked up on one line; "have the slower, less tuned cars
take wider, unoptimized turns, while the faster cars hold the inside and make
it harder for the player to pass". The circuit's racing line is its CENTRE
line (`tools/fgt/trackgeom.py`; the road is 48 texels wide, a car about 18).
A rival now aims beside it (`fgtr_line`):

- on a straight at its LANE, 7 texels to the side of the grid it started
  from (cars 1, 3, 5 left; 2, 4 right, so nobody crosses at the lights);
- through a bend at its LINE, which goes by its GRID PLACE — its place in
  the field's pace, since every field is laid out slowest on the row ahead
  of the player to quickest on pole: car 5 +12 texels toward the inside,
  car 4 +9, car 3 +4, car 2 −7, car 1 −12 (out wide). (First built as a
  per-driver number; audit-6 A6-1 found the slowest car holding the inside
  in five fields, the GRAND FINAL's the wrong way round. Audit-7 A7-2 then
  found the grid out of its MEASURED pace order in three fields, where the
  estimate had it right; since audit-7's remediation every field's grid is
  its pace order as measured on the emulator — `field_sweep.py --parked`,
  below — and `test_every_field_is_on_the_grid_in_its_measured_pace_order`
  measures all twelve.)

It blends from lane to line as the turn across the target waypoint grows to
16/256 of a turn. Its INTENDED offset is kept within the waypoint's room
(half width less 11 texels: 13 on most of a circuit, 21 on the start
straight). The point it AIMS at is then moved out by what aiming two
waypoints ahead cuts off a bend (96² / 2R: 1.18 texels per 256th of turn,
counted up to 24) — before that correction every rival, whatever its line,
drove 8 to 25 texels inside the centre line through the bends, and on the
walled NEON HARBOR spent 2–5 % of the race off the road, which is most of
why the stock car won STREET CUP 1. Where the car actually drives is the
physics' answer to that aim: on the tight circuits the hairpins (radius
under the look-ahead) still pull every car inward.

The cost is kept off the race's dearest frames: each waypoint's geometry
(right of travel, turn, room, cut) is worked out once at race setup
(`fgtr_geo`, `US_LGEO`); a car works its offset out once a waypoint and
caches it (`CAR_LDX`, `CAR_LDY`); and only one car may, and only on an even
race tick (`US_LINEB`), so a PAL two-tick frame does at most one — a rule
of the tick, not the frame, so both consoles stay tick-for-tick identical.
(Two wrong turns on the way, both caught by measurement: one car a tick
took a PAL frame to 297/312 lines and once over — audit-6 A6-3; and with the
line work inside the rival's alternate-tick aim, the odd cars, which aim on
odd ticks, never got an even tick and drove the centre line all race.)

*Tried and taken out: rivals passing one another.* A rival that found a car
no faster than itself just ahead in its own lane moved to the other lane.
It broke up trains, and it changed every race: four events moved off their
designed place at once, and the dearest PAL frame went to 297 of 312 lines.
Rivals still do not overtake one another; the fields are designed so that
they rarely need to (§ The field).

Measured on the final build, a race each with the scripted player (mean
offset from the centre line; straights + = right of travel; bends + =
inside), cars 1 → 5 (back of the grid → pole):

| circuit (event) | straights | bends | off the road |
|---|---|---|---|
| SUNSET BAY (ROOKIE CUP 1) | −6.6, +6.2, −5.8, +6.8, −5.4 | −5.7, +0.6, +4.5, +9.2, +9.6 | 0.1–0.2 % each |
| SAKURA RING (ROOKIE CUP 3) | −7.5, +6.6, −6.9, +7.0, −6.5 | +3.3, +4.6, +7.7, +9.6, +10.0 | 0.1–0.2 % |
| NEON HARBOR (STREET CUP 1) | −6.0, +6.3, −5.7, +6.5, −5.1 | +5.5, +7.7, +11.2, +14.9, +13.8 | 0.1 % |
| GRAND CIRCUIT (GRAND FINAL) | −6.9, +4.8, −5.7, +5.6, −5.7 | −1.4, +3.1, +6.3, +11.2, +10.9 | 2.0, 1.0, 5.1, 0.7, **6.3 %** |

Every car keeps its lane, and through the bends the order is the grid's on
every circuit — the quick cars inside the slow ones. Only on the open
SUNSET BAY are the back two OUTSIDE the centre line; on the tight circuits
"wide" means less far inside. And on GRAND CIRCUIT the cars holding the
inside run wide onto the grass for 5–6 % of the race: an inside line taken at
the centre line's advised speed is too fast for its fast bends (§8).
`test_rivals_keep_their_lanes_and_take_their_drivers_lines_through_bends`
holds the SUNSET BAY row.

**The field.** Each event's five rivals are chosen against the car the event
is meant for — the class's cheapest, with no parts — using
`tools/fgt/field_estimate.py`, a lap-time estimate made from the game's own
tables (the line's advised speeds, the car's rows, the driver's shares): one
rival about 3 % quicker a lap (as measured since audit-7, the leaders are
1–2.6 % quicker on eleven events; WORLD GP 1's is 7 %, and the catch-up
holds it 4 s up the road), then four at about +2.6 %, +4.8 %, +7.2 % and
+10 %, no two of them the same car and driver, the quickest on pole and the
slowest on the row ahead of the player. Two rules came from the emulator and
not from the estimate. Nobody but the leader may be within 2 % a lap of the
stock car, **or reach more than 97 % of its top speed**: there is no
slipstream in the game, and on a circuit taken flat out a rival as fast down
the straight cannot be passed whatever the lap times say (ROOKIE CUP 1's
first field was "3 % slower" and the stock car could not get through it).
A clean drive in the unmodified car is meant to be a podium; winning takes
parts, or the next car. The first build's fields were five near-identical
cars on one line at one pace, which is why they ran as a train.

*Round 3* (the rivals' lines, above). The lines changed every field's real
pace, so every event was raced again, more than once, with
`tools/fgt/field_sweep.py --laps` (every car's laps; the first is a standing
lap), and the estimate was made line-aware (a wide line is a longer way
round; each slot of a field designed with its grid place's line). What the
measurements taught, each one contradicting a design:

1. The sweep's own driver aimed two waypoints ahead and cut every bend, as
   the rivals had; on RED MESA its passes on the inside put it on the grass,
   and two events "dropped" to fourth and sixth until it was given the
   rivals' cut correction.
2. Rivals do not overtake one another, so a field with several cars near
   one pace forms a train the stock car cannot get through: the passing rule
   is 4 % (every rival but the leader at least 4 % slower a lap; targets
   +4.5, +6.5, +8.5, +11), and on WORLD GP 1, where RED MESA's straights
   decide the lap, at most 92 % of the stock car's top speed.
3. With lines by grid place the pole car always holds the inside, and on
   fast bends that is slower, not quicker (§8). Round 3 measured that from
   RACE laps and put the pole car 7–11 % slower than estimated on GRAND
   CIRCUIT and NEON HARBOR — but in a race the catch-up eases a leader well
   ahead of the player, so those were eased laps (point 4).
4. *Audit-7 (A7-6, A7-2).* The leaders designed with that correction lapped
   5.6–9.4 % quicker than the stock car and finished 12–15 s up the road, and in
   three fields the grid was not the measured pace order. A rival's own pace
   is now measured with the player out of the race: `field_sweep.py
   --parked` parks the player's car far off the circuit and counts it home
   (the catch-up applies only while the player races), so nobody eases and
   nobody is in anyone's way. The non-leaders' parked laps agree with their
   race laps within 0.08 % (40 of 42; WORLD GP 2's cars 1 and 4 within 0.8 %); the leaders', parked, were
   1–6 % slower than estimated, not 9–11. And on NEON HARBOR and PINE RIDGE a
   field's measured spread came out about half the estimate's, so a field
   designed on the estimate alone bunched up: the remediation's fields were
   set by measurement.

So the estimate carries three measured corrections per event —
`EVENT_BIAS` (the rivals, leader excluded), `PLAYER_BIAS` (the stock car:
5 % quicker than estimated on NEON HARBOR) and `LEADER_BIAS` (the pole car)
— made by `field_estimate.py --calibrate` from a `--laps` sweep (the stock
car) and `--parked` runs (every rival, leader included, uneased). The values
in the file are those calibrated on the build before audit-7's remediation;
the fields themselves are DATA, and `--design` is a starting point, not a
reproduction. Redesigned in round 3: STREET CUP 1, STREET CUP 3, PRO TROPHY
3, WORLD GP 1, WORLD GP 2, GRAND FINAL. Changed again in audit-7's
remediation, all measured parked until every grid was in pace order:

| event | change | parked flying laps, cars 1 → 5 (s), and the stock car's |
|---|---|---|
| STREET CUP 1 | round 3's back four kept (in order); a slower leader (BISON t2 TOURER for BISON t3 BRAKER) | 80.13, 78.60, 78.30, 77.27, **72.60** (−1.5 %); stock 73.68 (leader before: 66.73, −9.4 %) |
| STREET CUP 3 | a new field from `--design` (the old one's cars 2 and 3 inverted) | 80.50, 80.07, 77.97, 76.77, **70.84** (−2.5 %); stock 72.57 (before: cars 2 / 3 at 80.60 / 82.23; leader 68.47, −5.6 %) |
| PRO TROPHY 3 | back four kept (in order); a slower leader (AEGIR t1 STEADY for AEGIR t3 CHARGER) | 67.84, 66.16, 66.03, 64.40, **61.10** (−1.8 %); stock 62.20 (leader before: 57.13, −8.2 %) |
| WORLD GP 1 | the leader and car 4 kept, the old car 2 moved to car 3, two new cars behind (cars 1 / 2 and 3 / 4 were level to 0.07 s) | 42.03, 40.93, 39.83, 39.10, **33.70** (−7.1 %); stock 36.27 (before: 40.20, 40.27, 39.10, 39.13) |
| WORLD GP 2 | the leader and three of its cars kept, regridded (car 3 was 3 % quicker than car 4), one car changed | 59.80, 56.60, 54.84, 54.44, **50.77** (−2.5 %); stock 52.08 (before: car 3 53.60, car 4 55.47) |
| GRAND FINAL | a new field from `--design`; then a slower leader (AEGIR t2 BRAKER for t2 ACE) | 65.97, 65.03, 64.10, 63.36, **58.17** (−2.6 %); stock 59.75 (leader before: 56.03, −6.2 %) |

Result: the stock class car second in all twelve (§5), and every field's grid
in its measured pace order (§6, `test_every_field_is_on_the_grid_in_its_measured_pace_order`).

**Catch-up, one way only.** A rival eight waypoints or more ahead of the
player (about 400 texels) eases its pace by a sixteenth, twenty-four or more
by an eighth. Nobody behind the player is ever sped up, and a leader the
player closes on stops easing. Rivals do not buy parts as the career goes
on: an event's field is fixed, so money spent on the car is always felt.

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

---

## 3. The program

`game/forge_gt/main.asm` composes kit features (scene manager, input, fade,
OAM runtime, split band, region, audio) with this rail's own. The code bank
is linked at `$80:8000` and runs in FastROM; ROM blobs are placed by the
allocator across 125 32 KB windows (`vendor/rom/lorom_4m.cfg`).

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

**Sound.** The driver plays two effects at once and takes one queued effect
a frame, so the engine note is a ladder of 24 one-grain effects a semitone
apart, re-queued every tenth of a second if the frame's slot is free; cues
go in the frame they happen; surface loops (squeal, kerb, off-road) fill in
behind. The rev step comes from a five-gear model (speed as 64ths of the
car's own top speed, by the hardware divider), and chases its target one
step a frame — so a gear change is heard as the note falling.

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

**The career.** A 64-byte block: credits (BCD, added in decimal mode), four
garage slots each with a model, a paint and a 24-bit mask of fitted parts,
event progress and best places, the driver's three initials and the options
byte; bytes 52..63 are spare (52 was round 4's SV_OPEN in the code's first
build, read by nothing: a save with it set loads as any other). The battery holds **three** of them (192 bytes; slot *s* at *s* × 64),
each with its own magic word and checksum, and the block is written to its
slot on every purchase, sale, change of car, change of option and result —
except in a DEBUG session ("The code"), when nothing is. A
slot that fails either check is an empty slot — NEW GAME on the DRIVERS page
— never a half-read career. There is one copy of each: a write torn by a
power cut loses that career (accepted; see §8).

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
  RAM only. All 8 KB of cartridge RAM stay byte for byte as they were before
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
| PAL: frames that overran, 7 s from the start, full grid | 0 | same |
| PAL ÷ NTSC distance covered in 5 real seconds of throttle | within 1.5 % of 1.0 (asserted); the tick counts and the distance are identical | same |
| PAL ÷ NTSC heading turned in 2 real seconds of lock | within 3 % | same |
| Start lights, real time | 3.33 s on both | same |
| The race's VBlank work | ends by line 254 (VBlank is lines 225..261) over 2,400 frames each of three events, with a rescue every 400 | profiling build, `tools/fgt/vblank_probe.py` (a stamp at the hook's exit) |
| Uninitialised memory read | none on the paths walked: power-on → title → every menu page with and without a car → 7 s of racing | `test_forge_gt_frontend.py` — a path test, not a proof for paths it does not walk |
| ROM tick-for-tick against the Python driving model | exact, 10 car/part sets × ~390 ticks | `test_forge_gt_tuning.py` |
| Where the event's own stock car finishes, driven by a script (follows the line with the rivals' cut correction, brakes for the line's advised speeds, pulls out to pass on the side of the road the other car is not on; no parts) | after audit-7's remediation: **2nd on all twelve events**, the leader 1.4–2.5 s ahead at the flag on ten (4.1 s WORLD GP 1, 6.2 s WORLD GP 2), at most 1 % of a race off the road, no rescues (round 3's final build: 2nd on all twelve, but 12–15 s behind the leader on STREET CUP 1 and 3, PRO TROPHY 3 and the GRAND FINAL — audit-7 A7-6). Every rival's own pace, the player parked and counted home (`--parked`): every grid in its pace order; the four redesigned leaders 1.5–2.6 % quicker a lap than the stock car (they were 5.6–9.4 %). `field_estimate.py --calibrate` on the build before the remediation (race laps for the stock car, parked laps for the rivals): the rivals within 0.1–2.2 % of the estimate, the stock car 5 % quicker than estimated on NEON HARBOR, the pole car 0.8–5.8 % slower than estimated (round 3 had 9–11 %, from eased race laps). The bracket: audit-7's `late` driver (later braking, 106 % in the corners) wins STREET CUP 1 and PRO TROPHY 3 by 2.0 and 3.0 s; on GRAND CIRCUIT it is slower than the sweep's driver and second. Round 2 (an earlier driver): 2nd on ten, 1st on two | `tools/fgt/field_sweep.py --laps`, `--parked`; `tools/fgt/field_estimate.py --calibrate`; `test_every_field_is_on_the_grid_in_its_measured_pace_order` |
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
| `test_forge_gt_frontend.py` (39) | the image; title upload against the art files; the prompt's blink in VRAM; START in the first second after power-on; dealer, garage (use; sell, asked twice; the only car refused; a full garage's refusal) and tune shop through refusals and purchases, with and without a car; panel text inside its panels; stat bars decoded from the panel map, with gain and loss previews; the turntable's 33 showroom frames against the artist's strips, inside the frame at every angle, on the garage, dealer and tune-shop pages; no sprite left over after a race; battery kept, tampered and virgin; **three careers in three slots of cartridge RAM**, independent byte for byte across power cycles, erased only on a second press, and a save from the first release taken as driver 1; the initials set the era's way (up / down the letter, left / right the position, read off the text layer with the chevrons), repeating when held, and written to the battery only on START; left / right on OPTIONS choosing once when held; the options byte in cartridge RAM and the tune shop's twenty names in each spelling; parts bought last-first with the levels the catalogue says; the new pages' text inside the panels; no uninitialised read on the paths walked (now through DRIVERS, NEW DRIVER and OPTIONS); round 4: **every weight on the dealer, tune shop and garage in kg and in lb** against the catalogue converted by the pound's definition, the preview's after-figure the garage's; **the title's code** — the fanfare on the DSP's effect voices, the gold line in VRAM, one career opened in cartridge RAM (every event, 5,000,000 CR, the dearest car bought, a power cycle), and a partial, wrong, random or menu-side entry opening nothing; **the title's effects** — the sweep's screenshot pixels exactly the logo's letters inside two bands at one position, 3 px a frame further each frame, the effect tiles and palettes in VRAM / CGRAM the tool's files; the glints' OAM runs centred on the headlights found in the picture; the glow's OAM with the prompt and its CGRAM wave; the title's frame cost (US_LOAD_V), no frame missed |
| `test_forge_gt_race_view.py` (26) | the Mode 7 map against the world file through forward / reverse / idle; **screenshot pixels of the floor band against a model built from the camera, the world, the tile set, the colours in CGRAM and the haze** on three circuits; the floor palette in CGRAM and the floor tiles in VRAM against the files (which is what makes those colours the files'); the floor texel under the player's car against its world position; the fade-in on the grid the race starts from; sky tiles and the panorama's measured parallax; every car's OAM box against the pinhole projection of its world position, and the angle it is drawn from; car slots against ROM frames; wheel-spoke and brake-lamp colours in CGRAM against each car's speed and pedals (and frozen in a pause); HUD text; the badge against a running order computed from positions alone — right when the player is clear, always on screen, at most four changes a second, never stale; digits, rev bar, lights sequence; the digits in mph (km/h × 159 / 256) with the MPH label and the gear's digit beside the rev bar, in both units; the corner arrow staying up through a change of grade; minimap and dots |
| `test_forge_gt_tuning.py` (22) | the ROM against the Python model tick for tick for ten car/part sets; a falsification test (each stat, two levels off, must be detected); and the outcomes a player sees — sprint, top speed read off the HUD, stopping distance, a held d-pad as an arc that scrubs nothing, braking into a corner without a slide, the handbrake's slide and its recovery, cornering grip, nose response, sector time; manual gears — each gear to its limiter and no further, one press one gear, a high gear labouring from rest, a low gear holding the car back, and an automatic career deaf to the shoulder buttons |
| `test_forge_gt_race_rules.py` (21) | two whole races (podium / off it): events once and in order, lap readout, banners against the sheet, zero overrun frames, no opaque sprite pixel dropped on an over-full line, the music fading at the flag and on CONTINUE, results page, prize by place, unlock, battery; rivals leave the grid forward; line-wiggling scores no lap; a cut line is found again; wrong way; pause; the race clock's cap; barriers are solid; the start line and painted run-off drive as road; a car held against a barrier is rescued without gaining ground, and SELECT does the same on the grid and at speed; grass caps speed; the PPU's sliver-drop order; the rivals keep their lanes and take their drivers' lines through bends (positions against the converter's centre line); every field's grid in its pace order, measured on the emulator with the player parked (all twelve events, each rival's first flying lap from its line crossings); the catch-up slows only a rival far ahead, by its rates, and never brakes it; the first event is a podium for its own stock car (a whole race); a manual box labouring on open grass is not rescued |
| `test_forge_gt_audio.py` (6) | music sounding in every scene; **which song is in the audio CPU's memory** on the title, in the menu and on each of the six circuits, against the export's own song data; the engine voice's pitch rising a semitone a rev step; pause silences the driver; the music fading with the screen on title → menu and menu → race, and holding through a menu page that reloads its backdrop; every circuit's song fading to under a tenth before another loads |
| `test_forge_gt_region.py` (11) | NTSC and PAL probes compared in real seconds, full grid; the forty frames after a SELECT rescue in the pack, at eight moments, on each console; one press of the shifter at each of ten frame phases is one gear on both; a manual career's race tick for tick the same on both (every car's state and the gearbox, three 15 s races, one shifting through the gears) and the gear changing on the same ticks; WORLD GP 1's first 20 s scanned frame by frame on each console, none dropped and none over 95 %; a race's run home after the flag (ROOKIE CUP 3, one lap) to the scene's end on each console — on PAL every frame made a two-tick one — none dropped and none over 95 % |
| `test_fgt_tools.py` (12) | every blob in the ROM where the allocator put it; what the stat tables mean; pose and projection tables against the geometry; the catalogue; the packs |
| `test_fgt_{cars,sky,ui,show}_convert.py`, `test_fgt_tracks.py` (170) | the art converters, from the artists |

Not covered, in the order it would be worth adding: whole races beyond the
first event, car-to-car contact, sand, the results and sting songs, most of
the forty effects, sprites at the screen's left edge.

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
- **Frame budget.** The binding case found in round 3 was mid-race on PAL: a
  two-tick frame with the player driving through a bunched pack — 295 of 312
  lines on WORLD GP 1, found by scanning whole races (§5). Audit-7's
  remediation changed WORLD GP 1's back cars and that frame fell to 275; the
  dearest pre-flag frame measured on the final build is STREET CUP 2's PAL
  289 of 312. Audit-7 also found an overrun AFTER the flag (the podium
  sting's load, A7-1, fixed): the scans now run to the scene's end. The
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
  dives inside, and passes by moving off the line on the side of the road the
  other car is not on. With a cruder pass (22 texels, toward whichever side)
  it took to the grass and finished fifth in races it otherwise finishes
  second in. Audit-5 bracketed it with a slightly better driver (later
  braking, full grip in bends), who WINS STREET CUP 1, PRO TROPHY 3 and GRAND
  FINAL in the stock car by 16–22 s on the round-2 build: a skilled player
  will win some events without parts, which the design accepts. Round 3's
  redesigned leaders took that away (audit-7 A7-6: no scripted driver won
  anything); since its remediation audit-7's `late` driver wins STREET CUP 1
  and PRO TROPHY 3 again (by 2.0 and 3.0 s), but on GRAND CIRCUIT it laps
  slower than the sweep's driver and is second. (Round 2's
  account of the stock car's two wins — "the catch-up is the likely reason" —
  was wrong for GRAND FINAL: its pole car was never 8 waypoints ahead, so
  never eased; it was simply slower than designed. Audit-5 A5-11.)
- **No slipstream.** A rival as fast as the player down the straights cannot
  be passed there; the fields avoid the case rather than the game solving it.
- **Manual gears are bare**: no clutch, no penalty for a missed gear beyond
  the limiter or the labouring engine, and a rescue leaves the gear where it
  was (in fifth, from rest, the car is slow until the driver changes down).
- **On fast bends the inside line is too fast.** A rival holding the inside
  takes the centre line's advised speed through a tighter radius; on GRAND
  CIRCUIT the two quickest cars of the GRAND FINAL run wide onto the grass
  for 5–6 % of the race, and on GRAND CIRCUIT and NEON HARBOR the pole car
  laps 9–11 % slower than the estimate (measured, and designed for:
  `LEADER_BIAS`). The fix is to scale the target speed by the line's radius
  (about 1 − d·κ/2); it costs a multiply in every aim, on the frames that
  set the PAL budget, and was not taken in round 3.
- **Rivals do not avoid each other or the player** beyond the push-apart
  and their own lines (§1.2); they do not defend or react to a car beside
  them, and can still stack up behind a slower car on the same side. A
  push can put a car against a barrier, where the rescue frees it (not
  reproduced on purpose; audit-1 finding 26). There is no difficulty setting.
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
