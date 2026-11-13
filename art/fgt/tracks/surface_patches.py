"""surface_patches.py — grass that drives as road, with nothing redrawn.

Rivals on GRAND CIRCUIT (track 5) run a little wide in two bends and touch the
grass beside the tarmac there (measured on the emulator over whole races of
STREET CUP 3 and GRAND FINAL: every off-road tick fell in these two areas,
all on the plain grass tile, none more than 3 tiles from the road's edge).

`tools/fgt/tracks_convert.py` reads this after it builds a floor. For each
area it takes the grass tiles within DEPTH tiles of the road (roadlike or
kerb) and points them at a copy of the same tile whose surface is road: the
pixels on screen are identical, only the surface table differs. The player
drives those cells at road speed too.

    track id -> list of (x0, y0, x1, y1, depth) in 8-texel tiles, x1/y1
    exclusive.
"""

PATCHES = {
    5: [
        (376, 195, 393, 232, 3),       # waypoints ~110-129
        (158, 176, 189, 194, 3),       # waypoints ~160-179
    ],
}
