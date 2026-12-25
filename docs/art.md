# How the art was made

Every car, circuit and backdrop started as a 3D model in Blender, then got squeezed
down to what a SNES can show. No art comes from another game.

## Cars

![The eight cars](readme/cars.png)

Each car is a 3D model on a turntable. Blender renders it from 33 angles at seven sizes,
from right in front of you to a dot on the horizon. A script turns each render into
pixel art.

All the cars share the same 15-color layout: five shades of paint, three of glass, and
one each for things like tires and headlights. That makes a few tricks cheap:

- **New paint** means changing five colors, not redrawing the car.
- **Spinning wheels** are two spoke colors swapping places.
- **Brake lights** are one red getting brighter.

The dealer and garage use a second set of pictures, rendered from a lower camera to
match the showroom floor.

## Circuits

![Six of the circuits from above](readme/circuits.png)

Tracks are modeled in 3D too, then rendered from straight above into one 4096-pixel
picture. That picture has to be rebuilt from just 256 small tiles in 80 colors,
which is where most of the work goes. The dots mark the racing line: green is
fast, red is slow.

From top left: SUNSET BAY, NEON HARBOR, RED MESA, ICE MIRROR, GREYWALL DAM and SEVEN
ARCHES.

## Skies

Each circuit has its own horizon that turns with you as you corner. Behind it, the
color changes line by line from the top of the screen down, which is how a SNES gets a
smooth sunset out of so few colors. The same trick fades the far end of the road into
the sky.

## Look around

- [`art/fgt/cars`](../art/fgt/cars), [`art/fgt/tracks`](../art/fgt/tracks),
  [`art/fgt/sky`](../art/fgt/sky): models, renders and scripts
- [`art/fgt/film`](../art/fgt/film): the intro film
- [`tools/fgt`](../tools/fgt): the converters that turn it all into SNES data

You don't need Blender to build the game. The finished renders are in the repo.
