#!/usr/bin/env python3
"""glacier_art.py — ICE MIRROR's tile art: the materials and the pixel work.

Everything theme_glacier.py draws is one of these: a whole 8 x 8 tile, a
16 x 16 (or 16 x 8, 16 x 32) object that stands on the 16-texel grid, or a
flat colour for polygons on the 8-grid. One char per texel; LEGEND maps chars
to materials. Kept apart from the theme so the plan reads as a plan.
"""
from __future__ import annotations

import math

from scene_core import ROAD, SAND, WALL, START, GRASS

MATS = [
    # --- the ploughed lane: glassy ice (ROAD) -----------------------------------
    ("ice", "#3c6498", ROAD),          # the mirror: deep twilight blue
    ("ice_l", "#4c78ac", ROAD),        # a soft reflection
    ("ice_g", "#6c98c8", ROAD),        # its gleam
    ("ice_d", "#305488", ROAD),        # under a crack, a polished patch
    ("ice_r", "#64689c", ROAD),        # the afterglow in the ice: a violet-rose band
    ("ice_R", "#8c7ca8", ROAD),
    ("frost", "#a0c0e0", ROAD),        # the lane's edge: snow dust on the ice
    ("mark", "#84a8d4", ROAD),         # a tyre's scratch
    ("paint_w", "#f8f8f8", ROAD), ("paint_r", "#d83838", ROAD),
    ("truss", "#404860", ROAD), ("truss_l", "#8088a0", ROAD),
    ("shade_i", "#284878", ROAD),      # the gantry's shadow on the ice
    ("start_w", "#f8f8f8", START), ("start_k", "#181830", START),
    # --- the shoulder: churned snow thrown up by the plough (SAND) ----------------
    ("sh", "#e4e8f8", SAND), ("sh_d", "#d4dcf4", SAND), ("sh_k", "#a8b4dc", SAND),
    ("sh_p", "#f8dcdc", SAND), ("truss_s", "#404860", SAND), ("truss_sl", "#8088a0", SAND), ("sh_shade", "#8c98d0", SAND),   # ...and the bank's long shadow
            # a clod's face to the afterglow
    # --- the snowbank and what stands on it (WALL) --------------------------------
    ("bank", "#f8f8f8", WALL), ("bank_m", "#f0d4dc", WALL), ("bank_s", "#6c7cc0", WALL),
    ("flag_r", "#d83838", WALL), ("flag_y", "#f0c838", WALL), ("pole", "#303048", WALL),
    ("bale", "#d8b860", WALL), ("bale_d", "#a88c40", WALL), ("tyre", "#282838", WALL),
    ("tyre_l", "#585870", WALL),
    # --- the lake's snow cover (GRASS: nobody gets there) --------------------------
    ("snow", "#a8b4dc", GRASS), ("snow_l", "#d8c8e0", GRASS), ("snow_d", "#8c9ccc", GRASS),
    ("glare", "#7c94c8", GRASS),       # wind-swept bare ice, far from the course
    ("shadow", "#8490c4", GRASS),      # a cast shadow on the lake's snow
    ("glow_a", "#f0c8b0", GRASS), ("glow_b", "#d4c4dc", GRASS),      # firelight on snow
    # --- pines, rock (WALL) ----------------------------------------------------------
    ("pine_k", "#142c38", WALL), ("pine_d", "#1c4040", WALL), ("pine_m", "#2c5c50", WALL),
    ("pine_s", "#7088ac", WALL),       # snow on the boughs, in the dusk's shade
    ("rock", "#5c6078", WALL), ("rock_l", "#8c90a8", WALL), ("rock_d", "#3c4058", WALL),
    # --- huts, the fire, the things people brought (WALL) -----------------------------
    ("hut_o", "#f08030", WALL), ("hut_O", "#c05c20", WALL),
    ("hut_r", "#d03838", WALL), ("hut_R", "#982828", WALL),
    ("hut_y", "#f0c838", WALL), ("hut_Y", "#c09828", WALL), ("board", "#d83838", WALL),
    ("slate", "#404860", WALL), ("slate_l", "#586078", WALL), ("lit", "#f8e070", WALL),
    ("wood", "#8c6038", WALL), ("wood_d", "#6c4828", WALL),
    ("fire_y", "#f8f060", WALL), ("fire_o", "#f89030", WALL), ("fire_r", "#c84020", WALL),
    ("char", "#403028", WALL), ("dark", "#202030", WALL), ("steel", "#9098b0", WALL),
    ("white", "#f8f8f8", WALL), ("hole", "#284878", WALL),
]

LEGEND = {
    ".": "ice", "l": "ice_l", "g": "ice_g", "d": "ice_d", "r": "ice_r", "R": "ice_R",
    "W": "start_w", "K": "start_k", "t": "truss", "T": "truss_l", "w": "paint_w", "e": "paint_r",
    "<": "truss_s", ">": "truss_sl", "s": "sh", "S": "sh_d", "z": "sh_k", "Z": "sh_p", "~": "frost",
    "b": "bank", "c": "bank_m", "B": "bank_s",
    "n": "snow", "N": "snow_l", "m": "snow_d", "q": "shadow", "a": "glow_a", "A": "glow_b",
    "k": "pine_k", "D": "pine_d", "M": "pine_m", "P": "pine_s",
    "o": "rock", "O": "rock_l", "p": "rock_d",
    "1": "hut_o", "2": "hut_O", "3": "hut_r", "4": "hut_R", "5": "hut_y", "6": "hut_Y",
    "v": "slate", "V": "slate_l", "y": "lit", "u": "wood", "U": "wood_d",
    "f": "fire_y", "F": "fire_o", "x": "fire_r", "h": "char", "j": "dark", "i": "steel",
    "H": "white", "X": "hole", "E": "flag_r", "Y": "flag_y", "I": "pole",
    "C": "bale", "Q": "tyre", "G": "tyre_l", "J": "bale_d",
}

# ---------------------------------------------------------------------------------
# the ice (whole road tiles only). Nothing here has a period under 16 texels:
# the base tile is flat, every variant is placed singly or in a long run.
# ---------------------------------------------------------------------------------
ICE = "\n".join(["........"] * 8)

# a soft reflection, running north-south: a cap, a body, a cap
STREAK_V = ["""
........
........
...l....
...l....
..lgl...
..lgl...
..lggl..
..lggl..""", "\n".join(["..lggl.."] * 8), """
..lggl..
..lggl..
..lgl...
..lgl...
...l....
...l....
........
........"""]
# ...and east-west
STREAK_H = ["""
........
........
......ll
....llgg
..llgggg
......ll
........
........""", """
........
........
llllllll
gggggggg
gggggggg
llllllll
........
........""", """
........
........
ll......
ggll....
ggggll..
ll......
........
........"""]
# the afterglow, low in the ice: wide, violet-rose, east-west only
ROSE_H = ["""
........
......rr
....rrRR
..rrRRRR
....rrRR
......rr
........
........""", """
........
rrrrrrrr
RRRRRRRR
RRRRRRRR
RRRRRRRR
rrrrrrrr
........
........""", """
........
rr......
RRrr....
RRRRrr..
RRrr....
rr......
........
........"""]
# hairlines: a single skate-thin reflection (ends where it ends)
THIN_V = "\n".join([".....l.."] * 8)
THIN_H = "\n".join(["........"] * 5 + ["llllllll"] + ["........"] * 2)

# cracks: a light hairline with its dark underside, running between the
# middles of a tile's sides (N, E, S, W) — any walk on the tile grid is a crack
CRACK = {
    "NS": "\n".join(["...ld..."] * 8),
    "EW": "\n".join(["........"] * 3 + ["llllllll", "dddddddd"] + ["........"] * 3),
    "NE": """
...ld...
...dl...
....dl..
.....dll
......dd
........
........
........""",
    "ES": """
........
........
........
......ll
.....ldd
....ld..
...ld...
...ld...""",
    "SW": """
........
........
........
ll......
ddl.....
..dl....
...ld...
...ld...""",
    "NW": """
...ld...
..ld....
.ld.....
ld......
d.......
........
........
........""",
    # a fork: the north-south crack throws a branch east
    "NSE": """
...ld...
...ld...
...ldl..
...lddll
...ld.dd
...ld...
...ld...
...ld...""",
}
# skate scratches: short arcs inside one tile
SCRATCH = ["""
........
.....l..
....l...
...l....
..l.....
..l.....
........
........""", """
........
........
.ll.....
...ll...
.....l..
......l.
........
........"""]

# --- the shoulder -------------------------------------------------------------------
SH = """
ssssssss
ssssssss
sssssSss
ssssssss
ssssssss
ssssssss
sSssssss
ssssssss"""
# churned: clods the plough left
SH_CLOD = ["""
ssssssss
sZZsssss
sZZzssss
sszzssss
sssssZZs
sssssZZz
sssssszz
ssssssss""", """
ssssssss
sssssZss
ssssZZzs
sssssszs
sZZsssss
ZZZzssss
szzzssss
ssssssss"""]
# snow dust the wind has laid across the ice, east-west: a cap, a body, a cap
WISP = ["""
........
........
........
......~~
...~~~~~
........
........
........""", """
........
........
........
~~~~~~~~
~~~~~~~~
........
........
........""", """
........
........
........
~~~~~...
~~......
........
........
........"""]

# --- the snowbank: piled snow, soft lumps (low contrast: the blue is its shadow
# side, drawn as a fringe of whole tiles) ---------------------------------------------
BANK = """
bbbbbbbb
bbbccbbb
bbccccbb
bbbcccbb
bbbbbbbb
cbbbbbbc
ccbbbbcc
cbbbbbbc"""
FLAG = {
    "r": """
bbbbbbbb
bbIbcbbb
bbIEEcbb
bbIEEEEb
bbIEEbbb
cbIbbBbc
ccIBBBcc
cbbbbbbc""",
    "y": """
bbbbbbbb
bbIbcbbb
bbIYYcbb
bbIYYYYb
bbIYYbbb
cbIbbBbc
ccIBBBcc
cbbbbbbc""",
}
# a marker pole from above: a red-and-white top, a shadow
POLE = """
bbbbbbcc
bbEEEbbc
cEHHHEbb
cEHEHEbb
bEHHHEBb
bbEEEBBb
bbbBBBcc
bbbbbbbc"""
# on the shoulder, in front of the bank: a hay bale, a stack of tyres
BALE = """
bbbbbbbb
bCCCCCCb
bCJCCJCB
bCCCCCCB
bCJCCJCB
bCCCCCCB
bbBBBBBB
bbbbbbbb"""
TYRES = """
bbbbbbbb
bbQQQQbb
bQGGGGQb
bQGbbGQB
bQGbbGQB
bQGGGGQB
bbQQQQBB
bbbBBBBb"""
PYLON = "\n".join(["EEEEHHHH"] * 4 + ["HHHHEEEE"] * 4)

# --- the lake -------------------------------------------------------------------------
SNOW = "\n".join(["nnnnnnnn"] * 8)
# wind drift: a low ridge lit on its west-north face, running east-west
DRIFT = ["""
nnnnnnnn
nnnnnnnn
nnnnnnNN
nnnnNNNN
nnnnnmmm
nnnnnnnn
nnnnnnnn
nnnnnnnn""", """
nnnnnnnn
nnnnnnnn
NNNNNNNN
NNNNNNNN
mmmmmmmm
nnnnnnnn
nnnnnnnn
nnnnnnnn""", """
nnnnnnnn
nnnnnnnn
NNNNnnnn
NNNNNNnn
mmmmmmmn
nnnnnnnn
nnnnnnnn
nnnnnnnn"""]

# the hole a fisherman cut, his sledge beside it
HOLE = """
nnnnnnnn
nnNNNnnn
nNXXXNnn
nNXXXNuu
nNXXXNuu
nnNNNnmm
nnnnnnnn
nnnnnnnn"""
# a snowmobile, 16 x 8, nose to the east
SLED = """
nnnnnnnnnnnnnnnn
nnnnnnnnnnnnnnnn
niinnn555555iinn
nnnjjj555HH5555n
nnnjjj555HH5555n
niinnn555555iinn
nnnmmmmmmmmmmmmn
nnnnnnnnnnnnnnnn"""
# roofs: a lit pitch and a shaded one (whole tiles), a row of lit windows
ROOF_SLATE = "\n".join(["vvvvvvvv", "vvvvvvvv", "VVVVVVVV", "vvvvvvvv"] * 2)
WINDOWS = """
vvvvvvvv
VVVVVVVV
vvvvvvvv
jjjjjjjj
jyyjyyjj
jyyjyyjj
jjjjjjjj
qqqqqqqq"""
CABIN_WIN = """
44444444
44444444
jjjjjjjj
jyyjyyjj
jyyjyyjj
jjjjjjjj
qqqqqqqq
qqqqqqqq"""
PLANK = "\n".join(["uuuUuuuU"] * 3 + ["UUUUUUUU"] + ["uuuUuuuU"] * 3 + ["UUUUUUUU"])
# the start gantry from above: a ladder truss (it runs north-south)
TRUSS = """
tTTTTTTt
tTttttTt
tTttttTt
tTttttTt
tTTTTTTt
tTttttTt
tTttttTt
tTttttTt"""

# the bonfire, 16 x 16, on its own firelight
FIRE = """
aaaaaaaaaaaaaaaa
aaaaaaaaaaaaaaaa
aaaaaahhhhaaaaaa
aaaahhxxxxhhaaaa
aaahxxFFFFxxhaaa
aaahxFFffFFxhaaa
aahxFFffffFFxhaa
aahxFfffHfffxhaa
aahxFffHHffFxhaa
aahxFFffffFFxhaa
aaahxFFffFFxhaaa
aaahxxFFFFxxhaaa
aaaahhxxxxhhaaaa
aaaaaahhhhaaaaaa
aaaaaaaaaaaaaaaa
aaaaaaaaaaaaaaaa"""

# a boulder, 16 x 16, snow on its north-west shoulder
ROCK = """
nnnnnnnnnnnnnnnn
nnnnnnOOOOnnnnnn
nnnnOOPPPOOOnnnn
nnnOPPPPOOOoonnn
nnOPPPOOOooooonn
nnOPPOOOoooooopn
nOOOOOOooooooopm
nOOOOOoooooooppm
nOOOOooooooopppm
nnOOoooooooppppm
nnoooooooopppppm
nnnooooopppppmmm
nnnnooppppmmmmmn
nnnnnnpppmmmmmnn
nnnnnnnmmmmmnnnn
nnnnnnnnnnnnnnnn"""

# a fishing boat frozen in beside the jetty, 16 x 32, bow to the north
BOAT = """
nnnnnnnnnnnnnnnn
nnnnnnn44nnnnnnn
nnnnnn4HH4nnnnnn
nnnnn4HuuH4nnnnn
nnnn4HuuuuH4nnnn
nnnn4HuuuuH4mnnn
nnn4HuuuuuuH4mnn
nnn4HuUUUUuH4mnn
nnn4HuuuuuuH4mnn
nnn4HuHHHHuH4mnn
nnn4HuHvvHuH4mnn
nnn4HuHvvHuH4mnn
nnn4HuHyyHuH4mnn
nnn4HuHHHHuH4mnn
nnn4HuuuuuuH4mnn
nnn4HuUUUUuH4mnn
nnn4HuuuuuuH4mnn
nnn4HuuuuuuH4mnn
nnn4HuUUUUuH4mnn
nnn4HuuuuuuH4mnn
nnn4HuujjuuH4mnn
nnn4HuujjuuH4mnn
nnn4HuuuuuuH4mnn
nnnn4HuuuuH4mmnn
nnnn4HHHHHH4mmnn
nnnnn444444mmmnn
nnnnnnmmmmmmmnnn
nnnnnnnnnnnnnnnn
nnnnnnnnnnnnnnnn
nnnnnnnnnnnnnnnn
nnnnnnnnnnnnnnnn
nnnnnnnnnnnnnnnn"""


def _crown(bg, shadow, cx, cy, rad, size=16):
    """a snow-laden pine from above: eight boughs, the dusk's snow on the
    north-west ones, a dark heart. `shadow` (a char or None) falls south-east."""
    rows = []
    for y in range(size):
        row = ""
        for x in range(size):
            best = None
            # the world tiles: take the nearest copy of the crown (for the forest)
            for ox in (-size, 0, size):
                for oy in (-size, 0, size):
                    dx, dy = x + 0.5 - cx - ox, y + 0.5 - cy - oy
                    d = math.hypot(dx, dy)
                    r = rad * (0.80 + 0.20 * math.cos(8 * math.atan2(dy, dx)))
                    if d < r and (best is None or d < best[0]):
                        best = (d, r, dx, dy)
            if best is None:
                ch = bg
                if shadow is not None:
                    dx, dy = x + 0.5 - cx - 3.0, y + 0.5 - cy - 3.0
                    if math.hypot(dx, dy) < rad * (0.80 + 0.20 * math.cos(8 * math.atan2(dy, dx))):
                        ch = shadow
            else:
                d, r, dx, dy = best
                nw = (-dx - dy) / (rad * 1.414)
                if d > r - 1.1:
                    ch = "k"
                elif d < rad * 0.22:
                    ch = "k"
                elif nw > 0.30 and (int(x) + int(y)) % 3 != 0:
                    ch = "P"
                elif nw > -0.15:
                    ch = "M"
                else:
                    ch = "D"
            row += ch
        rows.append(row)
    return "\n".join(rows)


FOREST = _crown("k", None, 8.0, 8.0, 8.4)          # the wood: crowns shoulder to shoulder
PINE = _crown("n", "q", 7.0, 7.0, 6.6)             # one pine on the lake's snow
