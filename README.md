<p align="center">
  <img src="docs/readme/title.png" alt="The SUPERFORGE GT title screen" width="512">
</p>

<h1 align="center">SUPERFORGE GT</h1>

<p align="center"><b>Buy a car. Race it. Spend the purse on parts. Feel the parts.</b></p>

SUPERFORGE GT is an original career racing game for the SNES. You
race Mode 7 circuits against five rivals, win prize money, and spend it on
cars and parts that change how the car drives. It is written in 65816
assembly and builds to a 6 MB cartridge image with battery saves.

**[Download the latest release (v0.15.0)](https://github.com/jreinach-alt/sf-gt/releases/latest)**,
in two builds. It is the same game in both:

| | Standard | Enhanced (MSU-1) |
|---|---|---|
| Download | `forge_gt.sfc` | `forge_gt_msu1.zip` |
| Plays on | A plain SNES: no extra chips | A cartridge or emulator with MSU-1 |
| Starts with | The logo and the title screen | A 40-second intro film with its own soundtrack |

**Not sure? Take the standard one.** Open it in an accurate SNES emulator
such as Mesen2, or copy it to a flash cartridge. For the enhanced build, see
[how to install it](#the-enhanced-build). The [changelog](CHANGELOG.md) lists
what each release added.

<p align="center">
  <img src="docs/readme/intro_film.gif" alt="The intro film: the SuperForge emblem becomes a car's wheel, then a race through a neon city and over ice" width="448"><br>
  <sub>A few seconds of the enhanced build's intro film, without its sound. The SNES plays it at 30 pictures a second.</sub>
</p>

<p align="center">
  <img src="docs/readme/race.gif" alt="A race start at SUNSET BAY: the pack pulls away through the first bends" width="512"><br>
  <sub>The start of a race at SUNSET BAY, from the v0.15.0 ROM. The car is driven through the pad by the project's test autopilot.</sub>
</p>

## How a career goes

1. **Buy a car.** You start with 12,000 credits and an empty garage. The
   dealer sells eight cars, from the PICO 13 (78 hp) to the AEGIR LM (560 hp,
   250,000 credits).
2. **Race in cups.** Twelve events: three Rookie Cups, three Street Cups,
   three Pro Trophies, two World GP rounds and the Grand Final. On NORMAL a
   podium opens the next event; on HARD you need a top-two finish.
3. **Earn credits.** The purse depends on where you finish. Lap times are
   kept, with your personal best and a course record for every track at every
   difficulty level.
4. **Tune the car.** The tune shop sells parts for the engine, turbo,
   exhaust, gearbox, tyres, suspension, brakes, weight and aero. Each car's
   class has its own list, and the shop shows what a part will do before you
   pay. You can also set the final drive shorter or longer for free.
5. **Win the Grand Final.** Winning it plays the ending and marks the career
   as champion. Then try it again on a harder level.

<table>
<tr>
<td width="50%" align="center"><img src="docs/readme/dealer.png" alt="The dealer: the AEGIR LM on the turntable" width="100%"><br><sub>The dealer</sub></td>
<td width="50%" align="center"><img src="docs/readme/tune_shop.png" alt="The tune shop previewing a TURBO KIT on the PICO 13" width="100%"><br><sub>The tune shop previews a part before you buy it</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/readme/greywall_dam.png" alt="GREYWALL DAM: a concrete road over open water" width="100%"><br><sub>GREYWALL DAM: miss the road and you're in the water</sub></td>
<td width="50%" align="center"><img src="docs/readme/orbit.gif" alt="After the flag the camera circles the player's car" width="100%"><br><sub>After the flag the camera circles your car</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/readme/seven_arches.png" alt="SEVEN ARCHES: cobbled streets through an old town" width="100%"><br><sub>SEVEN ARCHES, on cobbles</sub></td>
<td width="50%" align="center"><img src="docs/readme/maple_knot.png" alt="MAPLE KNOT: an autumn road" width="100%"><br><sub>MAPLE KNOT in autumn</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/readme/neon_harbor.png" alt="NEON HARBOR at night: four cars brake for the first corner, the bridge behind them" width="100%"><br><sub>NEON HARBOR at night, four into the first corner</sub></td>
<td width="50%" align="center"><img src="docs/readme/podium.png" alt="The ending: the car on the podium under fireworks" width="100%"><br><sub>Win the Grand Final and your car takes the podium</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/readme/results.png" alt="RESULTS: every lap time, a new personal best and a new course record" width="100%"><br><sub>Every lap is timed, with personal bests and course records</sub></td>
<td width="50%" align="center"><img src="docs/readme/garage.png" alt="The garage with the AEGIR LM" width="100%"><br><sub>The garage holds up to four cars</sub></td>
</tr>
</table>

## The enhanced build

MSU-1 lets a SNES cartridge stream data and CD-quality sound from a memory
card. The enhanced build uses it for one thing: the game opens with a
40-second film, and the film's last shot becomes the title screen. Everything
after that is the same as the standard build.

1. Unzip `forge_gt_msu1.zip`. It holds one folder with three files:
   `forge_gt_msu1.sfc`, `forge_gt_msu1.msu` and `forge_gt_msu1-1.pcm`.
2. Copy the whole folder to your flash cartridge's card, or anywhere on your
   PC for an emulator with MSU-1 support, such as Mesen2.
3. Start `forge_gt_msu1.sfc`.

Keep the three files together, and if you rename one, rename all three the
same way. START, A or B skips the film. If the cartridge has no MSU-1 or a
file is missing, the game starts with the standard build's intro instead.
It does the same on the earliest SNES consoles (CPU version 1), where the
film's data transfers could freeze the console.

**Bringing a career over.** Both builds use the same save format. Copy your
save and give it the ROM's name: `forge_gt.srm` becomes `forge_gt_msu1.srm`.

## Features

- **Eleven circuits over twelve events.** SUNSET BAY, PINE RIDGE, SAKURA RING,
  NEON HARBOR, RED MESA and GRAND CIRCUIT, then RUNWAY 27 (an airport course
  marked out with cones), ICE MIRROR (a frozen lake), MAPLE KNOT (an autumn
  road), GREYWALL DAM (a road over open water) and SEVEN ARCHES (cobbled
  streets). GRAND CIRCUIT comes back the other way round for the Grand Final.
- **A title screen that lives through an evening.** The sun sets, the moon
  rises and a high-speed train goes by, in step with the title song.
- **Eight cars and 23 parts.** Parts raise the stats they promise, up to the
  car's limit, and the difference is something you feel on the track: harder
  pull, shorter stops, more grip.
- **Rivals with their own lines.** Each of the five rivals is a car and a
  driver. They follow racing lines worked out for every track and pass a
  slower car when there's room. Below MAX, a rival well ahead of you eases off
  a little, so one mistake doesn't end your race; nobody behind you is ever
  sped up.
- **Difficulty levels.** NORMAL and HARD are always open. Winning the Grand
  Final on HARD opens MAX, and each MAX level up to MAX 9X opens the next.
  On MAX only a win opens the next event, and cars cost more, prizes pay
  less and rivals are faster.
- **Rocket start.** Press the throttle between the last start beep and the
  green light for a short boost off the line.
- **A pause menu** with RESUME, RESTART RACE and EXIT TO MENU.
- **Manual or automatic gears**, and MPH or KM/H. A new career picks the unit
  from the console (MPH on NTSC, KM/H on PAL), and you can change it in
  OPTIONS.
- **Three careers** saved on the cartridge's battery, each under the
  driver's initials.
- **Seventeen original songs** and more than 40 sound effects, including an
  engine voice for every car. You can hear rivals as they come near.

## Controls

| In a race | |
|---|---|
| B | Throttle |
| Y | Brake |
| A | Handbrake |
| Left / Right | Steer |
| R / L | Shift up / down (manual gears) |
| START | Pause menu |
| SELECT | Put the car back on the racing line |

In the menus, use the d-pad to move, A or START to accept and B to go back.
In the garage Y sells the car shown; on the DRIVERS page Y erases a career.
Both ask twice.

## Build and run

The build runs on Linux. From the repository root:

```bash
git clone https://github.com/jreinach-alt/sf-gt.git && cd sf-gt
bash tools/setup.sh      # installs cc65, SDL2, Pillow and pytest, builds the Mesen2 core
make forge_gt            # writes build/forge_gt.sfc (6,291,456 bytes)
make forge_gt_msu1       # writes build/forge_gt_msu1.sfc, the enhanced build
```

The film and its soundtrack are too big for the repository. Take the `.msu`
and `.pcm` files from the release and put them beside `forge_gt_msu1.sfc`.

The build is deterministic. On the `v0.15.0` tag it produces the release ROMs
byte for byte: `forge_gt.sfc` has md5 `30301c3ffba10d28f17b32e79c002153` and
`forge_gt_msu1.sfc` has md5 `f4432e43a8e4392485e13f6528e53c02`.

The game's tests (`tests/test_forge_gt_*.py`, `tests/test_fgt_*.py`) drive
the ROM on a patched Mesen2 core; `vendor/mesen_patches/apply.sh` builds it.

## Current state

The game is complete from the first race to the ending. It runs and saves on
a real console: it has been played on a 1992 US (NTSC) Super NES through an
FXPak Pro, intro film included. PAL consoles and other flash carts have not
been tested.

Other limits worth knowing:

- Rivals rarely pass each other. Their pace is close, so they mostly follow.
- There is no slipstream, time trial, two-player mode or replay.
- Balance was tuned with a scripted test driver, not with a crowd of
  players. A good driver will win some events without upgrades.
- In very busy packs the SNES sprite limit can clip the top of a car for a
  frame or two.
- Each career is kept as a single copy on the battery, so a power cut in the
  middle of a save can lose that career.

The full list is in the [design record](docs/fgt/design.md#8-known-limits).

## Technical details

A few things that make it tick:

- **The road is Mode 7 with a new matrix on every scanline.** The screen
  switches from Mode 1 (the HUD and a parallax sky) to Mode 7 at line 72,
  and HDMA feeds the floor's perspective from a 256 KB table of 512
  pre-computed headings. All eight HDMA channels are busy during a race.
  Distance fog fades the far road into the sky's colour at no extra CPU
  cost, on the same colour-math channels the sky gradient already uses.
- **Each track is a 4096 × 4096-texel world streamed from ROM.** The PPU's
  map only holds 128 × 128 tiles, so rows and columns stream in as you drive.
  Collision reads the same world data, so what you see and what you hit
  always agree.
- **1.3 MB of car frames share 16 KB of sprite memory.** Every car is
  rendered in Blender from 33 angles at 7 sizes; one frame is copied in each
  vertical blank, your car first, then the nearest one that's out of date.
- **The race runs at 60 ticks a second on NTSC and PAL alike**, and the two
  give the same race tick for tick.
- **It's a 6 MB ExHiROM cartridge** so that each of the twelve track layouts can
  be its own full world.
- **The intro film is 224 × 144 pixels in up to 256 colours at 30 pictures a
  second**, streamed from the card through MSU-1. The film's last picture and
  the title screen share the same pixels, so one turns into the other without
  a cut. The standard ROM contains no film code.

Where to read more:

- [Design and engineering record](docs/fgt/design.md): what was built, why,
  and every measured number.
- [The opening](docs/fgt/opening_spec.md): how the logo, the film and the title
  screen are joined, to the pixel and to the beat.
- [Audits](docs/audit/): independent reviews of each round of work.
- [Art bible](docs/fgt/art_bible.md) and
  [sound design](assets/fgt_audio/README.md).

Code lives in `game/forge_gt/` and `engine/features/fgt_*`, tools in
`tools/fgt/`, art sources in `art/fgt/`, audio in `assets/fgt_audio/`.

## Credits and licence

SUPERFORGE GT is an original game. Its cars, circuits, backdrops and intro
film were modelled and rendered in Blender for it, and its music and sound effects
were written for it. Every instrument is synthesised from code; there is no
recorded or ripped audio. No art, sample or melody comes from an existing
game.

- First-party code and content: zlib licence, see [`LICENSE`](LICENSE). The
  documentation, including these screenshots, is CC0.
- [Terrific Audio Driver](vendor/tad/) by Marcus Rowe (undisbeliever), zlib:
  the sound driver.
- Mesen2 by SourMesen and contributors, GPLv3: the emulator the tests use.
  `tools/setup.sh` fetches and builds it; it is not part of the ROM.
- Everything else vendored here is listed with its terms in [`NOTICE`](NOTICE).

Built with [SuperForge](https://github.com/jreinach-alt/SuperForge), the kit
and the chip demos. [KIT.md](KIT.md) describes the copy of the kit in this
repository.
