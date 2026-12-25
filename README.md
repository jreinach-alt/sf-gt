<p align="center">
  <img src="docs/readme/title.gif" alt="The SUPERFORGE GT title screen, PRESS START flashing" width="512">
</p>

<h1 align="center">SUPERFORGE GT</h1>

<p align="center"><b>Zero to champion in 16 bits.</b></p>

<p align="center">Eight cars. Twelve circuits. One championship.<br>
A brand-new racing game for the SNES.</p>

<p align="center"><b><a href="https://github.com/jreinach-alt/sf-gt/releases/latest">Download</a></b>
&nbsp;·&nbsp; <a href="#which-version-do-i-need">Which version do I need?</a></p>

<p align="center">
  <img src="docs/readme/race.gif" alt="A race start at SUNSET BAY" width="512">
</p>

## Welcome, driver!

You have 12,000 credits and a dream. The dream is the Grand Final. The credits
will get you a very small car.

Head to the DEALER first. The PICO 13 is cheap, cheerful and leaves you some
change for tyres. The SPARRA RS is faster, but it takes nearly everything you've
got. Choose well, because the ROOKIE CUP is waiting and five rivals are already on
the grid.

Finish well and you'll earn prize money. Spend it in the TUNE SHOP, where every
part changes how your car drives, or save up for something with a lot more
horsepower. Then go and find a harder race.

### Controls

| Button | In a race |
|---|---|
| B | Throttle |
| Y | Brake |
| A | Handbrake |
| Left / Right | Steer |
| L / R | Shift down / up (manual gears) |
| START | Pause |
| SELECT | Return to the track |

### The championship

| | |
|---|---|
| **ROOKIE CUP** | Three races. Learn the ropes. |
| **STREET CUP** | Three races. Bring better tyres. |
| **PRO TROPHY** | Three races. Bring a better car. |
| **WORLD GP** | Two races. Bring everything. |
| **GRAND FINAL** | One race, on a circuit you know, running backwards. |

A podium finish opens the next race. Too easy? HARD wants you in the top two. Win
the Grand Final on HARD and you'll unlock MAX, where only first place will do.

### The cars

| Car | Power | Price | |
|---|---|---|---|
| PICO 13 | 78 hp | 6,500 | Everyone starts somewhere. |
| SPARRA RS | 116 hp | 9,800 | No roof, no weight, no worries. |
| HALCYON C | 168 hp | 18,500 | A good all-rounder. |
| BISON V8 | 305 hp | 24,000 | Loves straights. Tolerates corners. |
| GLACIER X4 | 228 hp | 29,500 | Four-wheel drive, and it shows. |
| MERIDIAN GT | 296 hp | 46,000 | Does everything well. |
| NOVALUX S | 420 hp | 88,000 | The one on your bedroom wall. |
| AEGIR LM | 560 hp | 250,000 | A pure racing machine. Start saving. |

### Tips from the pit crew

- Press the throttle between the last beep and the green light for a **rocket start**.
- Tap the handbrake to swing the nose round a tight corner.
- On a twisty circuit, grip beats horsepower. Buy tyres.
- Stay off the grass. It's slower than it looks.
- Never switch off the power while the game is saving!

<table>
<tr>
<td width="50%" align="center"><img src="docs/readme/dealer.png" alt="The dealer: the AEGIR LM on the turntable" width="100%"><br><sub>The dealer</sub></td>
<td width="50%" align="center"><img src="docs/readme/tune_shop.png" alt="The tune shop previewing a TURBO KIT on the PICO 13" width="100%"><br><sub>The tune shop</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/readme/greywall_dam.png" alt="GREYWALL DAM: a concrete road over open water" width="100%"><br><sub>GREYWALL DAM. Stay out of the water.</sub></td>
<td width="50%" align="center"><img src="docs/readme/orbit.gif" alt="After the flag the camera circles the player's car" width="100%"><br><sub>Across the line</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/readme/seven_arches.png" alt="SEVEN ARCHES: cobbled streets through an old town" width="100%"><br><sub>SEVEN ARCHES</sub></td>
<td width="50%" align="center"><img src="docs/readme/maple_knot.png" alt="MAPLE KNOT: an autumn road" width="100%"><br><sub>MAPLE KNOT</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/readme/neon_harbor.png" alt="NEON HARBOR at night: four cars brake for the first corner, the bridge behind them" width="100%"><br><sub>NEON HARBOR</sub></td>
<td width="50%" align="center"><img src="docs/readme/podium.png" alt="The ending: the car on the podium under fireworks" width="100%"><br><sub>Win the Grand Final</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/readme/results.png" alt="RESULTS: every lap time, a new personal best and a new course record" width="100%"><br><sub>Results and records</sub></td>
<td width="50%" align="center"><img src="docs/readme/garage.png" alt="The garage with the AEGIR LM" width="100%"><br><sub>The garage</sub></td>
</tr>
</table>

## Which version do I need?

Both versions are the same game, with the same cars, circuits and music.

- **Standard** (`forge_gt.sfc`) is a single ROM. If in doubt, get this one.
- **Enhanced** (`forge_gt_msu1.zip`) also opens with a 40-second film. It's for
  flashcarts and emulators that support MSU-1.

<p align="center">
  <img src="docs/readme/intro_film.gif" alt="A few seconds of the intro film" width="448">
</p>

| Flashcart | Standard | Enhanced |
|---|---|---|
| FXPak Pro | ✅ Tested | ✅ Tested. Use firmware 1.11.1 or newer |
| SD2SNES | Should work | Should work. Use firmware 1.11.1 or newer |
| SD2SNES clones | Should work | Varies: some have broken MSU-1 audio |
| Super EverDrive X5, X6 | Should work | ❌ No MSU-1 |
| Super UFO Pro 8 | ❌ Too big: the cart stops at 4 MB, the game is 6 MB | ❌ |

| Emulator or FPGA | Standard | Enhanced |
|---|---|---|
| Mesen2 | ✅ Tested | ✅ Tested |
| Snes9x 1.55+, bsnes, ares | Should work | Should work |
| MiSTer (SNES core) | Should work | Should work |
| Analogue Pocket (SNES core) | Should work | ❌ No MSU-1 |

"Should work" means we haven't tried it ourselves. The same goes for PAL consoles.
If you have, [tell us how it went](https://github.com/jreinach-alt/sf-gt/issues)!

**Installing the enhanced version:** unzip it, copy the whole folder to your card
and start `forge_gt_msu1.sfc`. Keep the three files together and don't rename them.

**Already have a save?** Copy `forge_gt.srm` and name the copy `forge_gt_msu1.srm`.

## Build it yourself

You'll need Ubuntu or Debian, or Windows with
[WSL](https://learn.microsoft.com/windows/wsl/install). We build it on Windows with
Ubuntu in WSL.

```bash
git clone https://github.com/jreinach-alt/sf-gt.git && cd sf-gt
bash tools/setup.sh      # installs the tools
make forge_gt            # standard: build/forge_gt.sfc
make forge_gt_msu1       # enhanced: build/forge_gt_msu1.sfc
```

For the enhanced version, copy the `.msu` and `.pcm` files from the release and put
them next to the ROM.

## Under the hood

It's all 65816 assembly, on a 6 MB cartridge with no enhancement chips.

- The road is Mode 7, with a new scale and angle on every scanline.
- Each track is 16 times bigger than a Mode 7 map can hold, so it streams in as you
  drive.
- Cars are modelled in Blender and drawn from 33 angles at 7 sizes.

There's much more in the [design notes](docs/fgt/design.md), the
[art bible](docs/fgt/art_bible.md) and the [sound notes](assets/fgt_audio/README.md).

## Credits

All the art, music and sound was made for this game. The code is under the
[zlib licence](LICENSE); the docs and screenshots are CC0.

Sound driver: [Terrific Audio Driver](vendor/tad/) by Marcus Rowe (undisbeliever).
Testing: Mesen2 by SourMesen and contributors. The rest is in [NOTICE](NOTICE).

Built with [SuperForge](https://github.com/jreinach-alt/SuperForge), our SNES game
kit.
