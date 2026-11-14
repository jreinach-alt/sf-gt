<p align="center">
  <img src="docs/readme/banner.png" alt="SUPERFORGE GT: the title screen, a four-car pack at GRAND CIRCUIT, sunset at SUNSET BAY, night at NEON HARBOR" width="100%">
</p>

<h1 align="center">SUPERFORGE GT</h1>

<p align="center"><b>Buy a car. Race it. Spend the purse on parts. Feel the parts.</b><br>
An original career racing game for the SNES — six Mode 7 circuits, eight cars, five rivals a race —<br>
written in 65816 assembly and built to a 4 MB cartridge image.</p>

<p align="center"><sub>Built with the SuperForge kit — see <a href="KIT.md"><b>KIT.md</b></a>. Every screen on this page is a capture from the ROM this repo builds; every number is from the design record and its audits, linked where it is used.</sub></p>

---

<table>
<tr>
<td width="58%" valign="top">

### THE PITCH

You start with **12,000 credits** and an empty garage. The dealer has eight
cars, from the **PICO 13**, a 78 hp city car, to the **AEGIR LM**, a 560 hp
prototype at 250,000. Buy what you can afford, enter the first cup, and line
up at the back of a six-car grid. Five rivals start ahead of you, each one a
car *and* a driver — nine of them, from an ace to a learner — and each holds its
own line: the quick cars take the inside of a bend, the slow ones go wide.

Finish in the prize money and the purse goes to the **tune shop**: twenty
parts in nine kinds, bought in any order. Every part moves the car up or down
the rows of the handling tables, and the shop shows the gain (and, for an aero
kit, the loss) as green and red segments on the stat bars *before* you pay.
Then the car really does pull harder, stop shorter, grip longer or turn in
quicker on the circuit — the ROM is checked tick for tick against a Python
model of the physics, and the outcomes a player feels are measured with and
without the parts.

The design's own rule for the fields: *"A clean drive in the unmodified car is
meant to be a podium; winning takes parts, or the next car."*
(<a href="docs/fgt/design.md">design record</a>, §1.2). Twelve events later the
GRAND FINAL pays 60,000 for the win.

</td>
<td width="42%" valign="top">

### AT A GLANCE

| | |
|---|---|
| **Genre** | career racing, one player |
| **Cars** | 8 — 78 hp to 560 hp |
| **Circuits** | 6, each a 4096 × 4096-texel world |
| **Events** | 12 — three cups of three, a two-race grand prix, a final; 2 to 6 laps |
| **Rivals** | 5 a race, from 9 drivers |
| **Parts** | 20, in 9 kinds, any order |
| **Music** | 11 original songs, 40 sound effects |
| **Saves** | 3 careers on battery RAM, under the driver's initials |
| **Options** | km/h or mph; automatic or manual gears |
| **Consoles** | NTSC and PAL — 60 race ticks a second on both |
| **Cartridge** | 4 MB LoROM (4,194,304 bytes), FastROM, battery RAM |
| **Written in** | 65816 assembly |
| **Tests** | 299, on a cycle-accurate emulator |

</td>
</tr>
</table>

---

## THE CAREER

<table>
<tr>
<td width="50%" align="center"><img src="docs/readme/new_driver.png" alt="The NEW DRIVER page: three initials, NEO" width="100%"></td>
<td width="50%" align="center"><img src="docs/readme/dealer.png" alt="The dealer: the AEGIR LM on the turntable, 250,000 credits" width="100%"></td>
</tr>
<tr>
<td valign="top"><b>SIGN IN.</b> Three careers live on the cartridge's battery, each under three initials, set the way the era set them: up / down turns the letter, left / right moves along, <kbd>START</kbd> signs. Nothing is written to the battery until you do.</td>
<td valign="top"><b>THE DEALER.</b> The AEGIR LM: 560 hp, 920 kg, 250,000 credits — <i>NOT ENOUGH CR</i> on a starting purse of 12,000. Each car turns on a turntable from its own set of 33 showroom frames, rendered from the backdrop's own low camera.</td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/readme/tune_turbo.png" alt="The tune shop: a TURBO KIT on the MERIDIAN GT, 296 hp to 354 hp, previewed in green" width="100%"></td>
<td width="50%" align="center"><img src="docs/readme/tune_aero.png" alt="The tune shop: an AERO KIT, a red segment on TOP and green on GRIP" width="100%"></td>
</tr>
<tr>
<td valign="top"><b>THE TUNE SHOP.</b> A TURBO KIT on the MERIDIAN GT, previewed before the money is spent: 296 → 354 hp, 1,210 → 1,228 kg, and new green segments on ACC and TOP.</td>
<td valign="top"><b>EVERY PART IS A TRADE.</b> The AERO KIT gives two rows of grip and one of handling, takes a row of top speed (the red segment) and adds 14 kg. No part needs another first, and no part is matched on every stat by another for no more money — a test holds that.</td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/readme/garage.png" alt="The garage: the BISON V8 on the turntable, Y to sell for 14,400" width="100%"></td>
<td width="50%" align="center"><img src="docs/readme/unlocked.png" alt="The events list after a podium: ROOKIE CUP 2 open, its purse shown" width="100%"></td>
</tr>
<tr>
<td valign="top"><b>THE GARAGE.</b> Four slots. A car sells back for 60 % of its price (the BISON V8: 14,400 of 24,000), asked twice, and your only car is never for sale. <sub>(A three-car career written into memory the way a save would load it, by the test harness.)</sub></td>
<td valign="top"><b>THE LADDER.</b> A podium opens the next event. Here ROOKIE CUP 2 has just opened after a second place in ROOKIE CUP 1; the rest stay <i>LOCKED</i> until you earn them.</td>
</tr>
</table>

---

## LIGHTS OUT

<p align="center">
  <img src="docs/readme/grid.png" alt="The grid at GRAND CIRCUIT, start lights at red" width="49%">
  <img src="docs/readme/pack.png" alt="A four-car pack through a bend at GRAND CIRCUIT" width="49%">
</p>

**Left:** the grid at GRAND CIRCUIT, lights at red, the player's GLACIER X4 at
the back. The lights take 3.33 seconds on either console. **Right:** seven
seconds later, four cars into the first bend — the corner arrow at the top
calls it, three strengths of chevron for how hard the road turns.

<p align="center">
  <img src="docs/readme/pass.gif" alt="Three seconds at GRAND CIRCUIT: from fifth to second through a bend" width="66%"><br>
  <sub>Real frames, every second one (30 fps), 2×. GRAND CIRCUIT, STREET CUP 3: fifth to second through the bend.
  The driver is the project's scripted test driver (<code>tools/fgt/field_sweep.py</code>), not a person.</sub>
</p>

> **What the handling model is.** The nose turns at the car's HND rate; the
> direction of travel follows at its GRIP rate; the angle between them is
> slip. On the pedals alone slip is held to 4° and costs nothing, so a bend
> tighter than the tyres allow is taken wide — understeer is the whole
> penalty, and the reason tyres matter more than power on a twisty circuit.
> Hold <kbd>A</kbd> and the tyres let go.
> <sub>— condensed from the <a href="docs/fgt/design.md">design record</a>, §1.1</sub>

<table>
<tr>
<td width="50%" align="center"><img src="docs/readme/handbrake.png" alt="The MERIDIAN GT on the handbrake at SUNSET BAY, tyres smoking" width="100%"></td>
<td width="50%" valign="top">

**THE HANDBRAKE.** The MERIDIAN GT at SUNSET BAY with <kbd>A</kbd> held: the
slip opens up to 28°, the nose comes round half as fast again, the car drags
at half its brakes' rate and the tyres squeal and smoke past 4°. Let go and
the slide closes at 1.5° a tick.

**GRASS AND SAND** halve grip and acceleration and hold the car to 132 and
84 km/h — run wide and the pack is still in sight.

**STUCK?** A car on the throttle and going nowhere for a second and a half is
put back on the racing line, and <kbd>SELECT</kbd> does it at once. A rescue
can only lose ground, never gain it.

</td>
</tr>
</table>

### THE HUD, UP CLOSE

<p align="center"><img src="docs/readme/hud.png" alt="The race HUD over the PINE RIDGE sky" width="80%"></p>

Place badge (6TH of 6) · lap · race time · a rev bar that follows the gears,
with the gear's number at its end · speed in large digits (km/h or mph) ·
the corner arrow (here a hard left) · the circuit's minimap with a dot per car.
Start lights and banners — FINAL LAP, FINISH, PAUSE, WRONG WAY — come and go
in the same layer. Wheels turn and brake lamps light on every car.

---

## SIX CIRCUITS

Each is its own 4096 × 4096-texel world with its own tile set, palette, sky,
racing line and song.

<table>
<tr>
<td width="33%" align="center"><img src="docs/readme/sunset_bay.png" alt="SUNSET BAY" width="100%"><br><b>SUNSET BAY</b><br><sub>The coast, the sun on the water. ROOKIE CUP 1, PICO 13.</sub></td>
<td width="33%" align="center"><img src="docs/readme/pine_ridge.png" alt="PINE RIDGE" width="100%"><br><b>PINE RIDGE</b><br><sub>The mountain road: kerbs, run-off, snow on the peaks. ROOKIE CUP 2, PICO 13.</sub></td>
<td width="33%" align="center"><img src="docs/readme/sakura_ring.png" alt="SAKURA RING" width="100%"><br><b>SAKURA RING</b><br><sub>The short ring under a pale moon. ROOKIE CUP 3, SPARRA RS.</sub></td>
</tr>
<tr>
<td width="33%" align="center"><img src="docs/readme/neon_harbor.png" alt="NEON HARBOR" width="100%"><br><b>NEON HARBOR</b><br><sub>The walled city at night, a bridge on the skyline. STREET CUP 1, HALCYON C.</sub></td>
<td width="33%" align="center"><img src="docs/readme/red_mesa.png" alt="RED MESA" width="100%"><br><b>RED MESA</b><br><sub>The desert, where the straights decide the lap. STREET CUP 2, BISON V8.</sub></td>
<td width="33%" align="center"><img src="docs/readme/grand_circuit.png" alt="GRAND CIRCUIT" width="100%"><br><b>GRAND CIRCUIT</b><br><sub>Grandstands, balloons and a pit lane. STREET CUP 3, GLACIER X4.</sub></td>
</tr>
</table>

---

## THE FLAG

<p align="center">
  <img src="docs/readme/finish.png" alt="FINISH banner at SUNSET BAY, second place" width="49%">
  <img src="docs/readme/results.png" alt="RESULTS: you finished 2nd, prize 900, time 1'52&quot;66, next event unlocked" width="49%">
</p>

A first career, start to finish: initials, the PICO 13 bought at the dealer
for 6,500, ROOKIE CUP 1 over two laps of SUNSET BAY — **second, 1'52"66,
900 credits, NEXT EVENT UNLOCKED**, and the purse at 6,400. (Driven by the
scripted test driver. Over all twelve events it finishes second in each
event's own stock car with no parts — §5 of the record.)

---

## UNDER THE HOOD

<table>
<tr>
<td valign="top">

**THE PICTURE IS ALL HARDWARE.** Lines 0–23 are the HUD. Lines 24–95 are the
sky: a 512-pixel panorama with two parallax bands over a per-scanline colour
gradient. At line 96 the screen switches from Mode 1 to **Mode 7**, and the
floor below is drawn with a fresh perspective matrix on every scanline — fed
by two indirect HDMA channels from a 256 KB table of 512 baked headings, 0.7°
apart. The gradient carries on below the seam as distance haze. **All eight
HDMA channels are in use in a race**: two for the mode and layer split, two
for the Mode 7 matrix, three colour planes, one sky scroll.

**THE WORLD IS STREAMED.** A circuit is 512 × 512 Mode 7 tiles; the PPU's map
is 128 × 128. Two rows and two columns a frame come in from ROM at their
wrapped position — enough for two race ticks at the highest top speed in the
game. Collision reads the same ROM world under each car, so the picture and
the surface cannot disagree.

**1.3 MB OF CARS THROUGH 16 KB.** A car is 33 view angles × 7 sizes
(the other half-circle is a mirror), rendered from its Blender model at each
size's true camera elevation: 231 frames a model, 1.3 MB for eight, against
16 KB of sprite video memory. Each of the six cars owns a slot, and one
frame a VBlank is copied in from ROM — the player's car first, then the
nearest that is out of date. A car waiting its turn keeps its last frame, so
nothing blinks.

**VIDEO MEMORY, EXACTLY FULL.** 32,768 of 32,768 words: the Mode 7 map and
tiles, six car slots and the HUD sprites, the sky's tiles and map, the text
layer and the minimap.

**ONE CAMERA, ONE SOURCE.** A pinhole 30.5 texels above the ground, focal
length 192 px, horizon on line 81 — written down once
(`tools/fgt/geometry.py`) and imported by the pose table, the cars'
projection, the artists' render elevations and the tests.

**60 TICKS A SECOND, EITHER CONSOLE.** A PAL console shows 50 frames a second,
so the race runs a sixth tick in every fifth frame. Every car is stepped,
bumped and judged in both ticks, and the race is tick-for-tick the same on
NTSC and PAL — a test drives a manual-gearbox race on both and compares every
car's state.

</td>
</tr>
</table>

## BY THE NUMBERS

All measured on the cycle-accurate emulator. Sources: the
[design record](docs/fgt/design.md) §5 and [audit-8](docs/audit/forge_gt-audit-8.md).

| | |
|---|---|
| Frames that overran in a whole race, lights to flag (NTSC) | **0** — asserted by both whole-race tests |
| Dearest frame before the flag, the record's own whole-race scans | STREET CUP 2: 289 of 312 lines (PAL), 224 of 262 (NTSC) |
| Dearest frame audit-8 found | 299 of 312 lines on a PAL two-tick frame (WORLD GP 1, a driver sitting in the pack) — over the record's 95 % bar, **not dropped**; open as finding A8-1 |
| The run home after the flag, every frame made a PAL two-tick frame | at most 240 of 312 lines, none dropped |
| The ROM against the Python driving model | exact, tick for tick: 10 car/part sets × ~390 ticks |
| PAL ÷ NTSC distance covered in 5 real seconds of throttle | within 1.5 % of 1.0; the tick counts and distance are identical |
| Start lights, real time | 3.33 s on both consoles |
| The event's own stock car, no parts, scripted driver | **2nd on all twelve events**; every grid in its measured pace order |

---

## HOW IT WAS MADE

The game was built in rounds, and **no round was called finished by the
people who built it**. Every round was checked by an independent audit — a
separate agent that did not write the code, re-ran the tests, read the
rendered output on the emulator and wrote up what it found. Findings went to
a separate remediation, and that remediation went to *another* fresh audit.
Two rounds of changes came from the owner's own play-tests.

| audit | checked | verdict |
|---|---|---|
| [audit-1](docs/audit/forge_gt-audit-1.md) | the finished first implementation | FINDINGS — 29, five of them HIGH |
| [audit-2](docs/audit/forge_gt-audit-2.md) | [remediation-1](docs/audit/forge_gt-remediation-1.md) | REGRESSION — 27 of 29 closed; one fix opened a new HIGH |
| [audit-3](docs/audit/forge_gt-audit-3.md) | [remediation-2](docs/audit/forge_gt-remediation-2.md) | PARTIAL — 15 of 16 closed |
| [audit-4](docs/audit/forge_gt-audit-4.md) | [remediation-3](docs/audit/forge_gt-remediation-3.md) | REGRESSION — one, MEDIUM, contained |
| [audit-5](docs/audit/forge_gt-audit-5.md) | the [gameplay round](docs/audit/forge_gt-gameplay-impl.md) after the first play-test | PARTIAL |
| [audit-6](docs/audit/forge_gt-audit-6.md) | [round 3](docs/audit/forge_gt-round3-impl.md): rivals' lines, the initials screen, new fields | PARTIAL |
| [audit-7](docs/audit/forge_gt-audit-7.md) | [remediation-6](docs/audit/forge_gt-remediation-6.md) | PARTIAL |
| [audit-8](docs/audit/forge_gt-audit-8.md) | [remediation-7](docs/audit/forge_gt-remediation-7.md) | **REMEDIATION VERIFIED** — with one new MEDIUM and three LOW findings, left open and on the record |

**What the tests read.** 299 tests in twelve files. They assert on what the
hardware was given — video memory, sprite tables, palette memory, cartridge
RAM, the audio chip's registers and memory, screenshot pixels — and, where
they can, against a source the engine did not compute: the artists' files,
the ROM image, the catalogue, the camera module. The floor band of the race
is compared pixel by pixel with a model built from the camera, the world, the
tile set, the colours and the haze. The audio tests check *which song is in
the sound CPU's memory* on every screen and circuit. Where a test mirrors the
engine's own rule (the tick-for-tick physics model), an outcome test stands
beside it — sprint, top speed read off the HUD, stopping distance, cornering.
The full list is §6 of the [design record](docs/fgt/design.md); the
friction met on the way is in [`docs/fgt/`](docs/fgt/) (`dx_paper_cuts_*.md`).

---

## THE FINE PRINT

What the record itself says the game does not do, or does not do yet
([§8](docs/fgt/design.md)):

- **Not tested on a real console.** Everything here was measured on the
  emulator; every audit lists real hardware as not done.
- **The scanline sprite limit is exceeded** in dense packs. Effects are
  dropped first by construction; the whole-race tests find no opaque pixel
  lost in the race they drive, but with other cars and other drivers a frame
  or two can lose the top rows of a car.
- **No slipstream**, and **rivals do not overtake one another**; the fields
  are designed so that they rarely need to. There is no difficulty setting.
- **Balance is by a scripted driver**, not by play-testing with people at
  scale. A skilled player will win some events without parts.
- **Not in the game:** two players, time trial, replays, a pause menu (pause
  cannot quit a race), a paint shop, lap records, an ending after the final.
  RESULTS is a few lines of text.
- **After a long rescue the floor catches up** over up to most of a second.
- **One copy of each career** on the battery: a write torn by a power cut
  loses that career.

---

## CONTROLS

| in a race | |
|---|---|
| <kbd>B</kbd> | throttle |
| <kbd>Y</kbd> | brake |
| <kbd>A</kbd> | handbrake |
| <kbd>←</kbd> <kbd>→</kbd> | steer |
| <kbd>R</kbd> / <kbd>L</kbd> | change up / down (manual gears, an option) |
| <kbd>START</kbd> | pause |
| <kbd>SELECT</kbd> | back on the racing line |

| in the menus | |
|---|---|
| d-pad | move |
| <kbd>A</kbd> / <kbd>START</kbd> | accept |
| <kbd>B</kbd> | back |
| <kbd>Y</kbd> | sell the car shown (garage) · erase the career shown (DRIVERS) — each asked twice |

---

## BUILD IT, RUN IT

Linux, from the repo root. `tools/setup.sh` installs what is missing: the
cc65 assembler and linker (ca65 / ld65), the SDL2 libraries, the Mesen2
emulator core the tests drive, Pillow and pytest.

```bash
git clone https://github.com/jreinach-alt/sf-gt.git && cd sf-gt
bash tools/setup.sh
make forge_gt                        # -> build/forge_gt.sfc, 4,194,304 bytes
python3 -m pytest tests/test_forge_gt_frontend.py -q   # one of the GT test files
```

`build/forge_gt.sfc` is a 4 MB LoROM cartridge image with battery RAM. Open
it in an accurate SNES emulator — the tests use Mesen2. The build is
deterministic: the audited ROM's md5 is `78e5c8267e868c52cac3933eb4ea43ac`.
Running it on a console through a flash cartridge is the obvious next step,
and it has not been done yet (see the fine print).

The game's code is `game/forge_gt/` and `engine/features/fgt_*`; its tools are
`tools/fgt/`; art sources `art/fgt/`; audio `assets/fgt_audio/`; tests
`tests/test_forge_gt_*.py` and `tests/test_fgt_*.py`.

---

## CREDITS & LICENCE

**SUPERFORGE GT is an original game.** Its cars, circuits, skies, title and
menu backdrops were built and rendered in Blender for it, its font, panels
and HUD drawn in code, and all of it converted by its own tools (the [art bible](docs/fgt/art_bible.md) is the contract); the songs and
sound effects were written for it ([`assets/fgt_audio/`](assets/fgt_audio/)).
No art, sample or melody is taken from an existing game.

- **First-party code and content:** zlib licence — see [`LICENSE`](LICENSE).
  The documentation (including these screenshots) is CC0, per the same file.
- **Terrific Audio Driver** — Marcus Rowe (undisbeliever), **zlib**: the sound
  driver the game's music and effects run on.
- **Mesen2** — SourMesen and contributors, **GPLv3**: the emulator the tests
  drive; fetched and built by `tools/setup.sh`, never committed, not part of
  any ROM.
- Everything else vendored in this tree, with its provenance and terms, is
  in [`NOTICE`](NOTICE).

Built with the **SuperForge kit** — a declarative resource allocator for SNES
games, and the library of games built on it. Start at [**KIT.md**](KIT.md).
