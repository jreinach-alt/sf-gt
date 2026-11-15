#!/usr/bin/env python3
"""uipal.py — SUPERFORGE GT interface: the shared UI palettes (RGB888 authoring
values; the converter snaps them to BGR555).

Four 16-colour palettes are fixed by hand because several things share each:

  TEXT   BG palette 0 (CGRAM 0..15). The 2bpp font reads it as four 3-colour
         sets: n*4+1 = fill, n*4+2 = shadow, n*4+3 = highlight.
  PANEL  BG palette 1 (CGRAM 16..31), the BG2 panel tiles. Its last four
         entries double as 2bpp text palette 7 (a red text set), which is why
         13/14/15 are ordered fill / shadow / highlight.
  ICON   one OBJ palette for the 16x16 menu icons and the cursor.
  HUD    OBJ palette 6 in the race: HUD sprites AND the effects (smoke, dust,
         sparks, flame) — the ramps are chosen so both read.
"""

VIEW_BG = (40, 48, 80)       # what index 0 shows as in the source PNGs (never exported)

TEXT = [
    VIEW_BG,
    (200, 212, 240), (8, 8, 16), (255, 255, 255),      # 0 white
    VIEW_BG,
    (248, 176, 24), (8, 8, 16), (255, 232, 120),       # 1 gold  (selected / prices)
    VIEW_BG,
    (112, 124, 152), (8, 8, 16), (152, 164, 192),      # 2 dim   (disabled / labels)
    VIEW_BG,
    (64, 216, 104), (8, 8, 16), (176, 255, 192),       # 3 green (gain / affordable)
]
TEXT_SETS = {"WHITE": 0, "GOLD": 1, "DIM": 2, "GREEN": 3, "RED": 7}

PANEL = [
    VIEW_BG,
    (12, 17, 36),      # 1  panel interior
    (19, 26, 52),      # 2  interior, one step up
    (28, 38, 72),      # 3  interior sheen
    (42, 58, 102),     # 4  border dark / empty stat slot
    (80, 112, 168),    # 5  border mid
    (156, 192, 240),   # 6  border bright
    (244, 250, 255),   # 7  white
    (20, 42, 92),      # 8  blue dark   (header / selection)
    (36, 80, 168),     # 9  blue mid
    (72, 128, 224),    # 10 blue light
    (248, 192, 48),    # 11 gold
    (56, 216, 104),    # 12 green (gain)
    (240, 72, 64),     # 13 red (loss)        = red text fill
    (6, 7, 14),        # 14 near black        = red text shadow
    (255, 176, 160),   # 15 light red         = red text highlight
]

ICON = [
    VIEW_BG,
    (16, 16, 26),      # 1  outline
    (60, 68, 92),      # 2  steel dark
    (120, 132, 164),   # 3  steel mid
    (184, 196, 224),   # 4  steel light
    (250, 250, 250),   # 5  white
    (168, 96, 8),      # 6  gold dark
    (240, 176, 16),    # 7  gold
    (255, 236, 128),   # 8  gold light
    (120, 56, 24),     # 9  bronze dark
    (204, 116, 56),    # 10 bronze
    (232, 48, 40),     # 11 red
    (48, 120, 240),    # 12 blue
    (112, 208, 250),   # 13 cyan
    (48, 200, 80),     # 14 green
    (200, 64, 216),    # 15 magenta
]

# BADGE: the class badges (tuning phase 1) — a chrome letter on a plate in the
# class's colour. 2..5 and 14..15 are the chrome (sky white over a dark
# horizon over warm ground, the old airbrushed-chrome look); 6..13 the four
# classes' plate colours, dark and mid.
BADGE = [
    VIEW_BG,
    (8, 8, 16),        # 1  outline / shadow
    (52, 60, 88),      # 2  chrome dark
    (132, 146, 180),   # 3  chrome mid
    (204, 216, 240),   # 4  chrome light
    (255, 255, 255),   # 5  white
    (12, 92, 44),      # 6  class C dark (green)
    (40, 184, 84),     # 7  class C
    (16, 52, 148),     # 8  class B dark (blue)
    (60, 132, 248),    # 9  class B
    (124, 12, 24),     # 10 class A dark (red)
    (228, 52, 40),     # 11 class A
    (148, 92, 8),      # 12 class S dark (gold)
    (248, 196, 40),    # 13 class S
    (24, 36, 92),      # 14 chrome horizon
    (212, 160, 104),   # 15 chrome ground (warm)
]

HUD = [
    VIEW_BG,
    (8, 8, 12),        # 1  black (outline)
    (58, 58, 70),      # 2  grey dark     smoke 1
    (124, 124, 138),   # 3  grey mid      smoke 2
    (190, 190, 202),   # 4  grey light    smoke 3
    (250, 250, 250),   # 5  white
    (112, 14, 18),     # 6  red dark (unlit lamp)
    (236, 34, 34),     # 7  red
    (250, 132, 24),    # 8  orange
    (250, 216, 32),    # 9  yellow
    (255, 244, 160),   # 10 pale yellow (flame core, lamp glint)
    (12, 84, 34),      # 11 green dark (unlit lamp)
    (44, 220, 76),     # 12 green
    (140, 108, 68),    # 13 dust dark
    (204, 170, 122),   # 14 dust light
    (56, 156, 250),    # 15 blue
]


def snap555(rgb):
    """RGB888 -> the RGB888 a SNES shows for the nearest BGR555 colour."""
    out = []
    for c in rgb:
        v = min(31, (int(c) * 31 + 127) // 255)
        out.append((v << 3) | (v >> 2))
    return tuple(out)


def flat(pal):
    out = []
    for c in pal:
        out.extend(snap555(c))
    return out
