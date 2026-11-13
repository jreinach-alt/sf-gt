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
| Parts | twenty, in nine kinds (engine, turbo, exhaust, gearbox, tyres, suspension, brakes, weight, aero), with prerequisites |
| Money | prize money by finishing place; a car sells back for 60 % of its price; credits, garage and progress on battery RAM |
| Rivals | five a race, chosen per event (model, tune step, paint) |
| Music | eleven original songs — title, menu, results, two stings and one for each circuit — and forty sound effects (Terrific Audio Driver) |

**Controls.** Race: B throttle, Y brake, d-pad steers, START pauses, SELECT
puts the car back on the racing line. Menus: d-pad, A / START accepts, B goes
back; in the garage Y sells the car shown.

**On screen in a race.** Place badge, lap, race time, speed in large digits,
a rev bar that follows the gears, the circuit's minimap with a dot per car,
start lights, banners (FINAL LAP, FINISH, PAUSE, WRONG WAY), and a **corner
arrow** read off the racing line ahead — which way the road turns and how
hard, in three strengths. Wheels turn and brake lamps light (palette
animation, per car); tyres smoke in a slide and off the line; dust on grass;
sparks on contact.

**The loop.** Title → HOME (race, garage, dealer, tune shop, save) → an event
→ lights, laps, flag → results (place, prize, time, unlock) → the money goes
to the dealer or the tune shop → the next event.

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
HND rate; the direction of travel follows at the GRIP rate. When the nose
leads by more than the tyres allow, the excess is **slip**: it scrubs speed,
squeals, smokes, and is capped at 28°. One rule gives understeer on entry,
a slide that has to be caught, and the reason tyres matter more than power
on a twisty circuit. Grass and sand halve grip and acceleration and hold the
car to a speed cap; barriers stop a head-on hit and slide a glancing one.

**Rescue.** Barriers can make a pocket no steering gets out of (the inside
of a right-angle corner). Any car — a rival or the player — on the throttle
(and not the brake) and going nowhere for a second and a half is put back on
the racing line, at rest, facing along the circuit. "Going nowhere" is a
speed under a quarter texel a tick, or a tick that ends on the texel it began
on (a car square against a flat barrier keeps a speed and does not move).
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
for the readout). Fitting SPORT TYRES moves the car two GRIP rows up — and
the tune shop shows that as green segments on the stat bar before the money
is spent.

### 1.2 What the rivals do

Each car starts from its own grid slot with the line's last waypoint behind
it, so nobody turns round at the lights. A rival aims two waypoints ahead on the circuit's racing line (the cross
product of its travel direction with the offset to the target is the lateral
miss; the turn is proportional, capped at its own steering row), and holds
the line's advised speed scaled to its own grip. It runs the same physics as
the player with its own stat rows, so a tuned rival is faster because its
car is. Cars push each other apart on contact and the two speeds meet in the
middle.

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

---

## 3. The program

`game/forge_gt/main.asm` composes kit features (scene manager, input, fade,
OAM runtime, split band, region, audio) with this rail's own. The code bank
is linked at `$80:8000` and runs in FastROM; ROM blobs are placed by the
allocator across 125 32 KB windows (`vendor/rom/lorom_4m.cfg`).

| scene | features |
|---|---|
| title | `fgt_screen`, `fgt_text_bg` |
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
event progress and best places. It is mirrored to battery RAM with a magic
word and a checksum on every purchase, sale, change of car and result; a
block that fails either check starts a new career rather than being
half-read. There is one copy: a write torn by a power cut loses the career
(accepted; see §8).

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
needs — the first of the two ticks leaves the running order, the rev model
and the camera's pose to the second. Every car is stepped, bumped and judged
in both, so the race itself is tick-for-tick the same on either console. The
second tick takes no edge-triggered input (a press is one press), and events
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
| PAL: frames that overran, 7 s from the start, full grid | 0 | same |
| PAL ÷ NTSC distance covered in 5 real seconds of throttle | within 1.5 % of 1.0 (asserted); the tick counts and the distance are identical | same |
| PAL ÷ NTSC heading turned in 2 real seconds of lock | within 3 % | same |
| Start lights, real time | 3.33 s on both | same |
| The race's VBlank work | ends by line 254 (VBlank is lines 225..261) over 2,400 frames each of three events, with a rescue every 400 | profiling build, `tools/fgt/vblank_probe.py` (a stamp at the hook's exit) |
| Uninitialised memory read | none on the paths walked: power-on → title → every menu page with and without a car → 7 s of racing | `test_forge_gt_frontend.py` — a path test, not a proof for paths it does not walk |
| ROM tick-for-tick against the Python driving model | exact, 10 car/part sets × ~390 ticks | `test_forge_gt_tuning.py` |
| Sprite slivers on a line | over 34 on about one frame in a thousand of the scripted podium race (38 at most); opaque pixels in the dropped slivers: 0, asserted on every frame of both whole-race tests | `test_forge_gt_race_rules.py`, §2.4 |

The frame budget is the tightest thing in the game. The binding case found
is a full grid at point blank range on a PAL two-tick frame: 17 lines to
spare. On NTSC it is a frame after a rescue on PINE RIDGE: 27. The race kernel is 66 to 75
lines a tick with six cars by the profiling build's stamps (a PAL two-tick
frame costs about 79 lines more than a one-tick one), which is why a PAL
two-tick frame does its picture-only work once (§4): the running order, the
rev model and the camera pose in the kernel, and the HUD sprites that only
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
| `test_forge_gt_frontend.py` (24) | the image; title upload against the art files; the prompt's blink in VRAM; START in the first second after power-on; dealer, garage (use; sell, asked twice; the only car refused; a full garage's refusal) and tune shop through refusals and purchases, with and without a car; panel text inside its panels; stat bars decoded from the panel map, with gain and loss previews; the turntable's 33 showroom frames against the artist's strips, inside the frame at every angle, on the garage, dealer and tune-shop pages; no sprite left over after a race; battery kept, tampered and virgin; no uninitialised read on the paths walked |
| `test_forge_gt_race_view.py` (25) | the Mode 7 map against the world file through forward / reverse / idle; **screenshot pixels of the floor band against a model built from the camera, the world, the tile set, the colours in CGRAM and the haze** on three circuits; the floor palette in CGRAM and the floor tiles in VRAM against the files (which is what makes those colours the files'); the floor texel under the player's car against its world position; the fade-in on the grid the race starts from; sky tiles and the panorama's measured parallax; every car's OAM box against the pinhole projection of its world position, and the angle it is drawn from; car slots against ROM frames; wheel-spoke and brake-lamp colours in CGRAM against each car's speed and pedals (and frozen in a pause); HUD text; the badge against a running order computed from positions alone — right when the player is clear, always on screen, at most four changes a second, never stale; digits, rev bar, lights sequence; the corner arrow staying up through a change of grade; minimap and dots |
| `test_forge_gt_tuning.py` (16) | the ROM against the Python model tick for tick for ten car/part sets; a falsification test (each stat, two levels off, must be detected); and the outcomes a player sees — sprint, top speed read off the HUD, stopping distance, cornering grip, nose response, sector time |
| `test_forge_gt_race_rules.py` (16) | two whole races (podium / off it): events once and in order, lap readout, banners against the sheet, zero overrun frames, no opaque sprite pixel dropped on an over-full line, the music fading at the flag and on CONTINUE, results page, prize by place, unlock, battery; rivals leave the grid forward; line-wiggling scores no lap; a cut line is found again; wrong way; pause; the race clock's cap; barriers are solid; the start line and painted run-off drive as road; a car held against a barrier is rescued without gaining ground, and SELECT does the same on the grid and at speed; grass caps speed; the PPU's sliver-drop order |
| `test_forge_gt_audio.py` (6) | music sounding in every scene; **which song is in the audio CPU's memory** on the title, in the menu and on each of the six circuits, against the export's own song data; the engine voice's pitch rising a semitone a rev step; pause silences the driver; the music fading with the screen on title → menu and menu → race, and holding through a menu page that reloads its backdrop; every circuit's song fading to under a tenth before another loads |
| `test_forge_gt_region.py` (7) | NTSC and PAL probes compared in real seconds, full grid; the forty frames after a SELECT rescue in the pack, at eight moments, on each console |
| `test_fgt_tools.py` (11) | every blob in the ROM where the allocator put it; what the stat tables mean; pose and projection tables against the geometry; the catalogue; the packs |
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
- **Frame budget.** 17 lines spare on PAL (the start, on a two-tick frame)
  and 27 on NTSC (a frame after a rescue on PINE RIDGE) in the worst cases
  found (§5). PAL's margin is thin, and the test that guards it sits a line
  and a half under its own bar. Three audits each found a costlier frame than
  the record had; the cases tried are listed in §5, and a worse one may exist. No frame
  has been seen dropped in any run on this build; if one is, the cost is a
  dropped frame, not a fault.
- **The minimap is a thin line.** BG3 text tiles draw in front of every
  sprite, so the map is the racing line only, thin enough for a car's dot to
  show around it. Over GRAND CIRCUIT's grandstand it is hard to read.
- **Rivals do not avoid each other or the player** beyond the push-apart;
  they follow one line, do not defend, and stack up through a slower car. A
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
- **One save copy.** A battery write torn by a power cut loses the career.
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
