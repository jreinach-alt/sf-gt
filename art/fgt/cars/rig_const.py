"""rig_const.py — SUPERFORGE GT cars: numbers shared by the Blender rig and
the pixel pipeline.

Pure standard library, so both Blender's bundled Python and the project venv
can import it. Every race-camera number comes from tools/fgt/geometry.py; this
file only adds what is specific to the car sprites (supersampling, the palette
role layout, the per-tier anchor row).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tools" / "fgt"))
import geometry as G  # noqa: E402

N_MODELS = 8
N_ANGLES = G.SPRITE_UNIQUE            # 33 stored view angles, a = 0..32
ANGLE_STEP_DEG = 360.0 / G.SPRITE_ANGLES      # 5.625
TIERS = G.TIERS                       # (box_w, box_h, body_px)
N_TIERS = G.N_TIERS

# --- model space -------------------------------------------------------------
# Every car is built 2.0 units wide and 3.8 long (length = 1.9 x width, the
# engine's 7.7 x 14.6 texel car), nose towards +Y, wheels on z = 0.
HALF_W = 1.0
HALF_L = HALF_W * G.CAR_L / G.CAR_W   # 1.896
UNITS_PER_TEXEL = 2.0 * HALF_W / G.CAR_W


def px_per_unit(t: int) -> float:
    """sprite pixels per model unit in tier t (body width = TIERS[t][2] px)."""
    return TIERS[t][2] / (2.0 * HALF_W)


# --- the render ----------------------------------------------------------------
MARGIN = 6                            # spare sprite pixels rendered round the box
SUPERSAMPLE = [6, 6, 8, 10, 12, 16, 16]      # raw pixels per sprite pixel, per tier
SHOW_W, SHOW_H, SHOW_SS = 128, 80, 6
SHOW_FRAME = 40                       # timeline frame holding the showroom pose
SHOW_YAW_DEG = -146.0                 # nose towards the viewer, turned to the right

# --- anchors -------------------------------------------------------------------
# The ground point under the car's centre, as a sprite pixel. X is always the
# box centre line (the car is symmetric about x = box_w / 2, the seam between
# pixel box_w/2 - 1 and pixel box_w/2). Y is the ROW whose centre is the ground
# point. The art bible asks for box_h - 4 in every tier; that cannot hold in
# the near tiers (at 31.8 degrees a 57 px long car puts its rear ground edge
# 15 px below its centre), so the row is per tier and is published in
# anchors.json and fgt_car_meta.inc. See docs/fgt/dx_paper_cuts_cars.md.
ANCHOR_Y = [31, 35, 23, 25, 12, 12, 12]


def anchor(t: int) -> tuple[int, int]:
    return TIERS[t][0] // 2, ANCHOR_Y[t]


# --- the palette role layout (art bible section 2) ---------------------------
IDX_TRANSPARENT = 0
IDX_BODY = (1, 2, 3, 4, 5)
IDX_GLASS = (6, 7, 8)
IDX_TYRE = 9
IDX_SPOKE_A = 10
IDX_SPOKE_B = 11
IDX_LAMP = 12
IDX_TAIL = 13
IDX_TRIM = 14
IDX_OUTLINE = 15
# the SPARRA RS (model 1) only: its two seats' helmets, each in an entry of its
# own, painted per draw by the engine (lamp white in the driver's seat, trim
# grey in the other). The model's glass gives the two entries up: its dark
# step is drawn in tyre black, its glint in lamp white (MODEL_REMAP).
SEAT_MODEL = 1
IDX_SEAT_L = 6          # the figure in the car's LEFT seat (x < 0)
IDX_SEAT_R = 8          # ...in its right seat
# While a frame is being pixelated the two helmets carry these placeholder
# indices (outside the palette, so no despeckle / glint rule touches them);
# seat_finish() then moves them, and the model's glass, to their entries.
SEAT_TMP_L, SEAT_TMP_R = 16, 17


def seat_mirror(img):
    """A mirrored half of an end-on view: the left seat's figure lands in the
    right seat, so its placeholder becomes the right one's (and back)."""
    out = img.copy()
    out[img == SEAT_TMP_L] = SEAT_TMP_R
    out[img == SEAT_TMP_R] = SEAT_TMP_L
    return out


def seat_finish(img, model):
    """The last pixel step: on the SPARRA RS the glass gives up entries 6 and
    8 (dark glass -> tyre black, the glint -> lamp white) and the helmets take
    them. No other model has a seat figure."""
    out = img.copy()
    if model == SEAT_MODEL:
        out[img == IDX_GLASS[0]] = IDX_TYRE
        out[img == IDX_GLASS[2]] = IDX_LAMP
        out[img == SEAT_TMP_L] = IDX_SEAT_L
        out[img == SEAT_TMP_R] = IDX_SEAT_R
    elif ((img == SEAT_TMP_L) | (img == SEAT_TMP_R)).any():
        raise SystemExit(f"model {model}: a seat figure on a model that has none")
    return out

# material pass indices written by the rig into the green channel
MAT_ID = {
    "body": 1, "glass": 2, "tyre": 3, "spokeA": 4, "spokeB": 5,
    "lamp": 6, "tail": 7, "trim": 8, "shadow": 9, "bodydk": 10,
    "seatL": 11, "seatR": 12,
}
