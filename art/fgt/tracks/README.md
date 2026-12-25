# Circuits

![Six of the circuits from above](../../../docs/readme/circuits.png)

Every circuit starts as a list of corners in `track_defs.py`. Scripts turn that into a
road, Blender adds the scenery and renders the whole thing from straight above, and a
converter cuts the picture into SNES tiles.

## Fitting in 256 tiles

A whole circuit is a grid of 262,144 tiles, but the SNES can only store 256 different ones,
in 80 colors here. Shrinking a finished painting to fit left ragged curbs and broken lines.
So the art is built for the grid from the start: textures repeat every 8 pixels, scenery
snaps to the tiles, and straights only run at angles that repeat cleanly.

## What's here

| | |
|---|---|
| `track_defs.py` | The shape of every circuit |
| `scene_themes.py`, `theme_*.py` | The scenery |
| `track*_top.png` | The full renders, 4096 pixels square |
| `track*_overview.png` | A small map of each one, with the racing line |
| [`shots/`](shots) | Views from the driver's seat |

## Try it

To rebuild everything from the renders already in the repo:

```bash
python3 art/fgt/tracks/build_all.py --no-render
```

Leave off `--no-render` to render again from scratch. That needs Blender 4.2.

Our own detailed notes, circuit by circuit, are in [NOTES.md](NOTES.md).
