#!/usr/bin/env python3
"""end_fx.py — SUPERFORGE GT: the ending's fireworks, as data.

The ending (engine/features/fgt_end, docs/fgt/design.md §3 "The ending")
draws its fireworks as 8x8 sprites: a rising shell, then a burst of particles
that spread, slow, fall and fade. Everything they are made of is small and is
made here, by hand-drawn pixel rows and a few lines of arithmetic, into one
generated include the ending assembles into its own code bank (FARCODE):

  fgen_fx_chr    8 OBJ tiles (4bpp, 256 B): the shell, five burst stages from
                 a white-hot star to a dim spark, and the podium's "1" (8x16,
                 two tiles). fgt_show uploads them into the turntable slot's
                 spare columns (fgsh_fx_far).
  fgen_fx_pal    three OBJ palettes (48 words): GOLD, ICE and ROSE — the
                 front end's own gold, blue and red text hues (art/fgt/ui/
                 uipal.py) as five-step ramps from white-hot to ember. The
                 podium's "1" is drawn in GOLD's entries 6..8.
  fgen_lane_v0   a shell's launch speed for each of the six burst heights
                 (8.8 px a frame, negative = up): it slows by FGEN_SHELL_DECEL
                 a frame and bursts when it has slowed to FGEN_SHELL_BURST.
  fgen_dir       six bursts' particle velocities (two rotations x three sizes,
                 FGEN_P particles each, 8.8 px a frame).

  python3 tools/fgt/end_fx.py OUT.inc [--preview DIR]

Deterministic; no inputs but this file.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

P = 9                   # particles a burst
LANES = 6               # burst heights
LANE_Y = [26, 42, 58, 74, 90, 106]  # the burst's screen line, top to bottom
SHELL_Y0 = 224          # a shell starts here (the picture's last line + 1)
SHELL_DECEL = 48          # 8.8: a shell slows this much a frame (3/16 px)
SHELL_BURST = -384        # 8.8: ...and bursts when it is no faster than this
SIZES = [2.0, 2.6, 3.2]    # px a frame: a burst's three sizes
ROTS = [0.0, 20.0]      # degrees: two rotations of the P directions
INNER = 0.6             # the odd particles fly this fraction as fast: an
                        # inner ring (P is odd: five out, four in)
GRAVITY = 4             # 8.8 px a frame, added to every particle's vy a frame
DRAG_EVERY = 4          # frames: v -= v / 4 every this many frames

# --- the tiles: 8 rows of 8 colour indices ('.' = 0, transparent) -----------
# The burst stages are centred on pixel (3, 3): the ending places a sprite at
# the particle's position less 3.
TILES = {
    "shell": [
        "........",
        "........",
        "...2....",
        "..212...",
        "...2....",
        "...3....",
        "...4....",
        "...5....",
    ],
    "star": [                   # stage 0: white-hot, the burst's first frames
        "........",
        ".4.3.4..",
        "..323...",
        ".32123..",
        "..323...",
        ".4.3.4..",
        "........",
        "........",
    ],
    "plus": [                   # stage 1
        "........",
        "........",
        "...3....",
        "..323...",
        "...3....",
        "........",
        "........",
        "........",
    ],
    "spark": [                  # stage 2
        "........",
        "........",
        "...4....",
        "..434...",
        "...4....",
        "........",
        "........",
        "........",
    ],
    "dot": [                    # stage 3
        "........",
        "........",
        "........",
        "...44...",
        "...4....",
        "........",
        "........",
        "........",
    ],
    "ember": [                  # stage 4: the last, dimmest
        "........",
        "........",
        "........",
        "...5....",
        "........",
        "........",
        "........",
        "........",
    ],
    "one_top": [                # the podium's "1", upper half (GOLD 6..8)
        "...777..",
        "..78867.",
        ".788667.",
        "7866667.",
        ".77.667.",
        "....667.",
        "....667.",
        "....667.",
    ],
    "one_bot": [
        "....667.",
        "....667.",
        "....667.",
        "....667.",
        ".7776667",
        "78886667",
        "76666667",
        ".7777777",
    ],
}
ORDER = ["shell", "star", "plus", "spark", "dot", "ember", "one_top", "one_bot"]

# --- the palettes: RGB888, snapped to BGR555 --------------------------------
# entries 1..5: white-hot, bright, the hue, dim, ember (the front end's text
# hues: gold 248,176,24 / blue 72,128,224 / red 240,72,64 — uipal.py)
GOLD_ONE = [(248, 192, 48), (40, 24, 8), (255, 240, 160)]   # "1": fill, edge, light
PALETTES = {
    "GOLD": [(255, 250, 232), (255, 224, 112), (248, 176, 24), (176, 100, 16), (96, 48, 16)],
    "ICE":  [(240, 250, 255), (144, 212, 255), (72, 128, 224), (40, 66, 152), (20, 32, 84)],
    "ROSE": [(255, 240, 236), (255, 160, 150), (240, 72, 64), (144, 32, 48), (76, 16, 32)],
}
PAL_ORDER = ["GOLD", "ICE", "ROSE"]


def bgr555(rgb) -> int:
    r, g, b = (min(31, (c + 4) >> 3) for c in rgb)
    return r | g << 5 | b << 10


def tile_4bpp(rows: list[str]) -> bytes:
    assert len(rows) == 8 and all(len(r) == 8 for r in rows), rows
    px = [[0 if ch == "." else int(ch) for ch in r] for r in rows]
    assert all(0 <= v < 16 for r in px for v in r)
    out = bytearray(32)
    for y in range(8):
        for x in range(8):
            v = px[y][x]
            bit = 7 - x
            for p in range(4):
                if v >> p & 1:
                    out[(p >> 1) * 16 + y * 2 + (p & 1)] |= 1 << bit
    return bytes(out)


def palettes() -> list[int]:
    words = []
    for name in PAL_ORDER:
        pal = [(0, 0, 0)] + PALETTES[name] + GOLD_ONE
        pal += [(0, 0, 0)] * (16 - len(pal))
        words += [bgr555(c) for c in pal]
    return words


def s16(v: int) -> int:
    return v & 0xFFFF


def lane_v0() -> list[int]:
    """Each lane's launch speed (8.8, negative): the speed that, slowing by
    SHELL_DECEL a frame, has slowed to SHELL_BURST as it reaches the lane's
    line — solved, then checked by stepping it exactly as the ROM does."""
    out = []
    for y in LANE_Y:
        d = SHELL_Y0 - y
        v0 = -math.sqrt((SHELL_BURST / 256.0) ** 2 + 2.0 * SHELL_DECEL / 256.0 * d)
        v = round(v0 * 256)
        out.append(v)
    return out


def shell_path(v0: int) -> tuple[int, int]:
    """(frames, burst line) of a shell launched at v0, stepped like the ROM:
    y += vy, then vy += SHELL_DECEL, bursting once vy >= SHELL_BURST."""
    y, vy, n = SHELL_Y0 << 8, v0, 0
    while vy < SHELL_BURST:
        y += vy
        vy += SHELL_DECEL
        n += 1
    return n, y >> 8


def dirs() -> list[list[tuple[int, int]]]:
    sets = []
    for rot in ROTS:
        for s in SIZES:
            one = []
            for i in range(P):
                a = math.radians(rot + 360.0 * i / P)
                v = s * (INNER if i % 2 else 1.0)
                one.append((round(v * 256 * math.cos(a)), round(-v * 256 * math.sin(a))))
            sets.append(one)
    return sets


def burst_radius(vx: int) -> float:
    """How far a particle launched at vx (8.8) travels with the ROM's drag."""
    x, v = 0, vx
    for f in range(72):
        if f % DRAG_EVERY == 0:
            v -= v >> 2 if v >= 0 else -((-v) >> 2)
        x += v
    return x / 256.0


def emit(path: Path) -> None:
    chr_ = b"".join(tile_4bpp(TILES[n]) for n in ORDER)
    lines = [
        "; fgt_end_fx.inc — GENERATED by tools/fgt/end_fx.py; do not edit.",
        "; The ending's fireworks: tiles, palettes, shell speeds, burst velocities.",
        f"FGEN_FX_TILES = {len(ORDER)}",
    ]
    for i, n in enumerate(ORDER):
        lines.append(f"FGEN_T_{n.upper()} = {i}")
    lines += [
        f"FGEN_P = {P}                      ; particles a burst",
        f"FGEN_LANES = {LANES}",
        f"FGEN_SHELL_Y0 = {SHELL_Y0}",
        f"FGEN_SHELL_DECEL = {SHELL_DECEL}",
        f"FGEN_SHELL_BURST = {SHELL_BURST}",
        f"FGEN_GRAVITY = {GRAVITY}",
        f"FGEN_DRAG_EVERY = {DRAG_EVERY}",
        f"FGEN_DIR_SETS = {len(ROTS) * len(SIZES)}",
        f"FGEN_PALS = {len(PAL_ORDER)}",
        "fgen_fx_chr:",
    ]
    for i in range(0, len(chr_), 16):
        lines.append("    .byte " + ", ".join(f"${b:02X}" for b in chr_[i:i + 16]))
    lines.append("fgen_fx_pal:")
    pw = palettes()
    for i in range(0, len(pw), 8):
        lines.append("    .word " + ", ".join(f"${w:04X}" for w in pw[i:i + 8]))
    lines.append("fgen_lane_v0:                   ; 8.8 px a frame (up); "
                 + ", ".join(f"lane {i} bursts at line {shell_path(v)[1]} after {shell_path(v)[0]} frames"
                             for i, v in enumerate(lane_v0())))
    lines.append("    .word " + ", ".join(f"${s16(v):04X}" for v in lane_v0()))
    lines.append("fgen_dir:                       ; per set: FGEN_P x (vx, vy), 8.8 px a frame")
    for k, one in enumerate(dirs()):
        r = burst_radius(max(abs(v) for v, _ in one))
        lines.append(f"    ; set {k}: radius ~{r:.0f} px")
        lines.append("    .word " + ", ".join(f"${s16(vx):04X}, ${s16(vy):04X}" for vx, vy in one))
    path.write_text("\n".join(lines) + "\n")


def preview(out: Path) -> None:
    from PIL import Image
    pw = palettes()
    img = Image.new("RGB", (8 * len(ORDER) * 4, 8 * 3 * 4), (24, 20, 40))
    for p in range(3):
        for t, n in enumerate(ORDER):
            for y, row in enumerate(TILES[n]):
                for x, ch in enumerate(row):
                    if ch == ".":
                        continue
                    w = pw[p * 16 + int(ch)]
                    c = ((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3)
                    for dy in range(4):
                        for dx in range(4):
                            img.putpixel(((t * 8 + x) * 4 + dx, (p * 8 + y) * 4 + dy), c)
    out.mkdir(parents=True, exist_ok=True)
    img.save(out / "fgt_end_fx.png")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--preview")
    a = ap.parse_args()
    emit(Path(a.out))
    if a.preview:
        preview(Path(a.preview))
    return 0


if __name__ == "__main__":
    sys.exit(main())
