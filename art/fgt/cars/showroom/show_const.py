"""show_const.py — SUPERFORGE GT showroom turntable set: the numbers.

Pure standard library (Blender's bundled Python and the project venv both
import it). Two jobs:

1. THE VIEW. The showroom backdrops are Blender renders
   (art/fgt/ui/blender/scene_backdrops.py). Their camera is restated here and
   projected by hand, so the angle the car sprites are rendered from is DERIVED
   from the room the car stands in, not chosen:

       camera  at (0.15, -7.9, 1.50) aimed at (0.15, 0.4, 1.18), lens 31 mm on
               a 36 mm sensor, shift_y 0.02, picture 256 x 224 (rendered 3x and
               box-filtered down, no crop)
       home    the turntable: centre (-2.05, 0.4), deck top z = 0.185,
               deck radius 2.25
       shop    the lift bay: centre (-2.05, 0.6), floor z = 0

   A sprite is an ORTHOGRAPHIC picture; the backdrop is a perspective one. The
   orthographic view that agrees with the perspective picture at one point is
   the picture's local linear map there (its Jacobian). `view_at()` computes
   it and reports, for the ground point:

       screen          where the point lands in the 256 x 224 picture
       sight_deg       the depression of the line of sight (pure geometry)
       depression_deg  the depression an orthographic camera needs so a ground
                       circle is squashed exactly as the picture squashes one
                       there: asin((dy/dY) / (dx/dX))
       px_per_metre    the picture's scale at that point

   SHOW_DEPRESSION_DEG is `depression_deg` at the turntable centre, rounded to
   0.01 degree. tests/test_fgt_show_convert.py recomputes it and also checks
   the camera line in scene_backdrops.py still says what is restated here.

2. THE FRAME. Box, margin, anchor, scale, supersampling — shared by the
   Blender rig (render_show.py), the pixel pipeline (pixelate_show.py), the
   converter's inputs (show_meta.json) and the previews.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def cars_dir() -> Path:
    """art/fgt/cars — the race-sprite pipeline this set shares its models,
    palette and rig constants with. This folder lives either at
    art/fgt/cars/showroom/ (integrated) or art/fgt/_incoming/showroom/."""
    for cand in (HERE.parent, HERE.parents[1] / "cars"):
        if (cand / "rig_const.py").is_file() and (cand / "car_models.py").is_file():
            return cand
    raise SystemExit("show_const: cannot find art/fgt/cars (rig_const.py, car_models.py)")


CARS = cars_dir()
sys.path.insert(0, str(CARS))
import rig_const as RC  # noqa: E402

N_MODELS = RC.N_MODELS
N_ANGLES = RC.N_ANGLES                 # 33 stored view angles, a = 0..32
ANGLE_STEP_DEG = RC.ANGLE_STEP_DEG     # 5.625

# --- the backdrop camera (scene_backdrops.py, restated) -----------------------
CAM_LOC = (0.15, -7.9, 1.50)
CAM_TARGET = (0.15, 0.4, 1.18)
CAM_LENS_MM = 31.0
CAM_SENSOR_MM = 36.0
CAM_SHIFT_Y = 0.02
PICTURE_W, PICTURE_H = 256, 224
HOME_TABLE = (-2.05, 0.4, 0.185)       # turntable centre, on the deck's top face
HOME_TABLE_RADIUS = 2.25               # the deck ("tabletop")
HOME_LED_RADIUS, HOME_LED_Z = 2.54, 0.12
SHOP_BAY = (-2.05, 0.6, 0.0)           # lift centre, on the floor


def _camera_basis():
    fx, fy, fz = (CAM_TARGET[i] - CAM_LOC[i] for i in range(3))
    n = math.sqrt(fx * fx + fy * fy + fz * fz)
    f = (fx / n, fy / n, fz / n)
    # right = f x world-up, up = right x f  (Blender's track -Z, up Y)
    rx, ry, rz = f[1], -f[0], 0.0
    n = math.hypot(rx, ry)
    r = (rx / n, ry / n, 0.0)
    u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
    return r, u, f


def project(p):
    """World point -> (x, y) in the 256 x 224 picture, continuous pixel
    coordinates (x right, y down, (0, 0) the top-left corner of pixel 0, 0)."""
    r, u, f = _camera_basis()
    v = tuple(p[i] - CAM_LOC[i] for i in range(3))
    xc = sum(v[i] * r[i] for i in range(3))
    yc = sum(v[i] * u[i] for i in range(3))
    zc = sum(v[i] * f[i] for i in range(3))
    focal = CAM_LENS_MM / CAM_SENSOR_MM * PICTURE_W          # sensor fit: width
    # shift_y lifts the view frame by shift * width: the scene moves DOWN
    return (PICTURE_W / 2 + focal * xc / zc,
            PICTURE_H / 2 - focal * yc / zc + CAM_SHIFT_Y * PICTURE_W)


def view_at(p, h=1e-4):
    """The picture's local linear map at world point p, as an orthographic view."""
    x0, y0 = project(p)

    def d(axis):
        q = list(p)
        q[axis] += h
        a = project(q)
        q[axis] -= 2 * h
        b = project(q)
        return (a[0] - b[0]) / (2 * h), (a[1] - b[1]) / (2 * h)
    jx, jy, jz = d(0), d(1), d(2)
    dx = math.hypot(p[0] - CAM_LOC[0], p[1] - CAM_LOC[1])
    return dict(
        screen=(x0, y0),
        sight_deg=math.degrees(math.atan2(CAM_LOC[2] - p[2], dx)),
        azimuth_deg=math.degrees(math.atan2(p[0] - CAM_LOC[0], p[1] - CAM_LOC[1])),
        depression_deg=math.degrees(math.asin(-jy[1] / jx[0])),
        px_per_metre=jx[0],
        jacobian=(jx, jy, jz),
    )


def derived_depression_deg() -> float:
    return round(view_at(HOME_TABLE)["depression_deg"], 2)


def screen_point(p) -> tuple[int, int]:
    """The sprite's ground point for world point p: x = the pixel SEAM nearest
    the projected point (the anchor is a seam in x), y = the pixel ROW holding
    it (the anchor is a row centre in y)."""
    x, y = project(p)
    return int(math.floor(x + 0.5)), int(math.floor(y))


# --- the sprite frame -----------------------------------------------------------
BOX_W, BOX_H = 64, 48
BOX_MARGIN = 2                         # no opaque pixel in the outer 2 px of the box
SHOW_DEPRESSION_DEG = 9.07             # == derived_depression_deg(); the test checks it
RACE_T0_DEPRESSION_DEG = 31.8          # what the menu showed before (tier 0)

# One scale for all 33 angles and all eight models: the largest at which every
# model, at every angle, with its outline, stays inside the margin. Found by
# `render_show.py --fit` (projects every vertex, no rendering) and then
# confirmed on the pixels by pixelate_show.py, which fails on any spill.
PX_PER_UNIT = 14.1                     # sprite pixels per model unit (car = 2.0 units wide)
ANCHOR_X = BOX_W // 2                  # the seam between pixels 31 and 32
ANCHOR_Y = 40                          # the row whose centre is the ground point

RENDER_MARGIN = 6                      # spare sprite pixels rendered round the box
SUPERSAMPLE = 6                        # raw pixels per sprite pixel

# light: one point sun on the centre plane, above and a little in front of the
# car (towards the camera), like the ring light over the turntable
SUN_ELEV_DEG = 64.0
SUN_ENERGY = 2.6


def half_circle_angle_deg(a: int) -> float:
    return ANGLE_STEP_DEG * a


if __name__ == "__main__":
    for name, p in (("home turntable", HOME_TABLE), ("shop bay", SHOP_BAY)):
        v = view_at(p)
        print(f"{name}: picture ({v['screen'][0]:.2f}, {v['screen'][1]:.2f})  "
              f"ground point {screen_point(p)}  line of sight {v['sight_deg']:.2f} deg down, "
              f"{v['azimuth_deg']:.2f} deg off the room axis;  local depression "
              f"{v['depression_deg']:.2f} deg;  {v['px_per_metre']:.2f} px/m")
        for nm, j in zip("XYZ", v["jacobian"]):
            print(f"    d(picture)/d{nm} = ({j[0]:+.3f}, {j[1]:+.3f}) px/m")
    print("SHOW_DEPRESSION_DEG derived:", derived_depression_deg())
