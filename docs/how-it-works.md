# How it works

SUPERFORGE GT runs on a stock SNES. There's no enhancement chip in the cartridge,
just 6 MB of ROM and a battery. Here's how the big pieces fit together.

![Six of the circuits from above](readme/circuits.png)

## The road

The road is a single Mode 7 layer. Mode 7 can rotate and scale one flat picture,
and that's all it can do, so the sense of depth has to be faked. The game changes
the rotation and scale on every line of the screen as it's being drawn: small and
far away near the horizon, large and close at the bottom.

Working that out live would eat the whole CPU. Instead, the ROM holds a finished set
of numbers for each of 512 camera directions, 256 KB in all. The console's HDMA
hardware feeds them to the screen, and the CPU barely gets involved.

The sky and the speedometer sit above the road in a different graphics mode. The
screen switches from Mode 1 to Mode 7 at line 72, on every frame.

## The tracks

A Mode 7 map is 1024 pixels square. At racing speed you'd cross that in a few
seconds, so every track here is 4096 pixels square, 16 times the area. The console
only ever holds the part around you. As you drive, new rows and columns of road are
copied in just beyond the edge of the screen.

The game checks what's under your tires using that same map. If it looks like grass,
it drives like grass.

## The cars

Each car is drawn from 33 angles at 7 sizes. The other angles are mirror images. All
that adds up to about 1.3 MB of car pictures, and the SNES has room for 16 KB of
sprites.

So each of the six cars in a race gets one slot, holding only the frame it needs right
now. One slot can be refreshed per screen update. Your car goes first, then the
nearest rival that needs a new frame. If a car has to wait its turn, it keeps its old
picture for a moment longer.

## The rivals

Rivals don't steer. Each circuit has three racing lines worked out in advance, with a
speed for every part of the lap, and each rival follows one of them. The fast cars
take the inside and the slower ones run wide.

They still react. A rival that catches a slower car picks a line with enough room and
goes past. Bump one off its line and it eases back on. On NORMAL and HARD, a rival
who gets too far ahead lifts off a little, so one mistake doesn't end your race. The
ones behind you never get a boost.

## 50 Hz and 60 Hz

PAL consoles draw 50 pictures a second instead of 60, which made a lot of SNES games
run slow in Europe. This one doesn't. On a PAL console it squeezes an extra step of
the race into every fifth picture, so a lap takes the same time everywhere.

## The intro film

The enhanced version streams its film from the memory card through MSU-1. It's 224 by
144 pixels, in up to 256 colors, at 30 pictures a second (25 on PAL). The black
borders aren't only for style. The console can only copy that much picture while it
isn't drawing, and the borders buy it the time.

The last shot of the film matches the title screen pixel for pixel, so one becomes the
other without a cut.

## How full is it?

| | Used in a race |
|---|---|
| Video memory (64 KB) | all of it |
| Colors (256) | all of them |
| HDMA channels (8) | all of them |
| Cartridge (6 MB) | all but about 43 KB |

## Reading the code

It's all 65816 assembly. Good places to start:

| | |
|---|---|
| The race | [`game/forge_gt/scenes/race.asm`](../game/forge_gt/scenes/race.asm) |
| Car handling and collisions | [`engine/features/fgt_race/fgt_race.asm`](../engine/features/fgt_race/fgt_race.asm) |
| Rivals | [`engine/features/fgt_race/fgt_lines.asm`](../engine/features/fgt_race/fgt_lines.asm) |
| The road | [`engine/features/fgt_persp/`](../engine/features/fgt_persp/) |
| Track streaming | [`engine/features/fgt_stream/`](../engine/features/fgt_stream/) |
| Cars, parts and prices | [`tools/fgt/gen_game_data.py`](../tools/fgt/gen_game_data.py) |
| The camera | [`tools/fgt/geometry.py`](../tools/fgt/geometry.py) |

See also [how the art was made](art.md) and [how the sound was made](sound.md).
