#!/usr/bin/env python3
"""gen_paints.py — SUPERFORGE GT cars: write paints.json.

A paint is a five-step body ramp (palette indices 1..5, darkest to lightest).
Each ramp is grown from one base colour: shadows fall towards blue and gain
saturation, highlights rise towards a warm white. Every colour is snapped to
what the SNES can show (5 bits a channel), so the PNGs and the hardware agree.

    python art/fgt/cars/gen_paints.py          # rewrites art/fgt/cars/paints.json
"""
from __future__ import annotations

import colorsys
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

NAMES = ["PICO 13", "SPARRA RS", "HALCYON C", "BISON V8",
         "GLACIER X4", "MERIDIAN GT", "NOVALUX S", "AEGIR LM"]

# (paint name, base colour = ramp step 4, the sunlit colour)
DEFAULTS = [
    ("sunflower", (240, 192, 32)),
    ("azure", (40, 104, 220)),
    ("quicksilver", (168, 178, 196)),
    ("ember orange", (232, 112, 24)),
    ("glacier white", (216, 222, 236)),
    ("signal red", (216, 44, 40)),
    ("ultraviolet", (140, 64, 208)),
    ("deep teal", (16, 156, 148)),
]
ALTERNATES = [
    ("carbon black", (64, 66, 80)),
    ("pit green", (40, 152, 72)),
    ("flamingo", (232, 96, 160)),
    ("midnight", (40, 56, 144)),
    ("acid lime", (160, 212, 40)),
    ("bronze", (168, 108, 52)),
    ("ice cyan", (56, 180, 232)),
    ("oxblood", (156, 28, 52)),
]
SHARED = {
    6: (16, 24, 48),       # glass, dark
    7: (48, 80, 128),      # glass, mid
    8: (160, 200, 240),    # glass, highlight
    9: (32, 32, 40),       # tyre / deep black
    10: (216, 216, 224),   # wheel spoke A
    11: (112, 120, 136),   # wheel spoke B
    12: (248, 248, 232),   # lamp white / chrome
    13: (208, 24, 40),     # tail-lamp red
    14: (88, 92, 104),     # trim / grille / underbody grey
    15: (8, 8, 24),        # outline and drop shadow
}


def snap(rgb):
    """Round to 5 bits a channel and expand back to 8 (what the PPU shows)."""
    out = []
    for v in rgb:
        v5 = max(0, min(31, int(round(v * 31 / 255.0))))
        out.append((v5 << 3) | (v5 >> 2))
    return out


def toward(h, target, k):
    d = (target - h + 0.5) % 1.0 - 0.5
    return (h + d * k) % 1.0


def ramp(base):
    r, g, b = (v / 255.0 for v in base)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    steps = []
    # Step 4 is the base colour itself: it is what a roof in full sun shows, and
    # the roof is most of what the chase camera sees. Steps 1..3 are shade,
    # step 5 the glint.
    #        lightness move, hue pull (blue for shade / warm for light), saturation gain
    for dl, hk, ds in ((-0.74, 0.18, 0.10), (-0.54, 0.11, 0.06), (-0.30, 0.05, 0.03),
                       (0.0, 0.0, 0.0), (0.44, 0.10, -0.12)):
        ll = l * (1 + dl) if dl < 0 else l + (1 - l) * dl
        hh = toward(h, 0.68, hk) if dl < 0 else toward(h, 0.13, hk)
        ss = max(0.0, min(1.0, s + ds))
        steps.append(snap([v * 255 for v in colorsys.hls_to_rgb(hh, ll, ss)]))
    for i in range(1, 5):
        assert steps[i] != steps[i - 1], f"ramp of {base} has a repeated step"
    return steps


# Paints whose ramp is set by hand rather than grown: white has to stay light
# in the shade or the car reads as blue.
BY_HAND = {
    "glacier white": [(84, 96, 136), (136, 148, 188), (188, 198, 224), (236, 240, 248),
                      (255, 255, 255)],
}


def ramp_for(name, base):
    if name in BY_HAND:
        return [snap(c) for c in BY_HAND[name]]
    return ramp(base)


def own(model):
    """A model's entries of its own in place of the shared ones. The SPARRA RS
    (model 1) draws no glass in 6 or 8: they hold its two seats' helmets, and
    the engine paints them per draw: lamp white in the driver's seat, trim
    grey (a headrest) in the other. As stored, the driver is in the left seat
    of an unmirrored frame (the units' MPH)."""
    if model != 1:
        return {}
    return {"own": {"6": snap(SHARED[12]), "8": snap(SHARED[14])}}


def main():
    doc = {
        "about": "SUPERFORGE GT car paints. Body ramps are palette indices 1..5 "
                 "(darkest to lightest); 'shared' are indices 6..15, 'own' a model's own "
                 "colours in place of shared ones. RGB888, "
                 "already snapped to SNES 5-bit. Written by gen_paints.py.",
        "models": [dict({"id": i, "name": NAMES[i], "paint": DEFAULTS[i][0],
                         "ramp": ramp_for(*DEFAULTS[i])}, **own(i)) for i in range(8)],
        "alternates": [{"id": i, "paint": n, "ramp": ramp_for(n, c)}
                       for i, (n, c) in enumerate(ALTERNATES)],
        "shared": {str(k): snap(v) for k, v in SHARED.items()},
    }
    (HERE / "paints.json").write_text(json.dumps(doc, indent=1) + "\n")
    print("wrote paints.json")


if __name__ == "__main__":
    main()
