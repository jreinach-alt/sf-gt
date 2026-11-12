"""blender_sky.py — SUPERFORGE GT: model and render the horizon elements.

Run inside Blender 4.2 (Cycles, CPU):

    blender -b --factory-startup -P art/fgt/sky/blender_sky.py -- \
        [--theme 0 ...] [--only NAME ...] [--out art/fgt/sky/render] [--threads 3]

Each theme's horizon is a diorama of ELEMENTS (a mountain range, a cloud bank,
a palm, a grandstand ...). Every element is real 3D geometry, lit by a sun and
a sky, and rendered on its own through an orthographic camera looking along
+Y: one Blender unit is one SNES pixel, the frame is the element's box, and
the render is SS times oversampled. `compose.py` then reduces each render to
the theme's colour ramps and assembles the 512 x 96 panorama.

MATERIAL CLASSES. The renders are not coloured for the eye: a surface's
diffuse colour names its CLASS (pure red = class 0, green = 1, blue = 2) and
its brightness is the white-light shading; grey emitters are class 3 with the
grey level as the value. compose.py maps (class, shading) onto the theme's
palette ramps, so the palette is designed, not inherited from a render.

The renders in art/fgt/sky/render/ are checked in; the build never runs this.
"""
import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenes  # noqa: E402
from skylib import Geo, setup_scene  # noqa: E402


def render_element(theme, name, spec, out, threads):
    w, h = spec["size"]
    sc = setup_scene(w, h, spec.get("sun", (0.5, -0.6, 0.6)), spec.get("sun_e", 3.0),
                     spec.get("amb", 0.25), threads, fill=spec.get("fill"))
    g = Geo()
    spec["build"](g, w, h)
    g.build(name)
    path = out / f"sky{theme}_{name}.png"
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print(f"SKY rendered {path.name} ({w}x{h} px, {len(g.f)} faces)")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--theme", type=int, nargs="*")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "render")
    ap.add_argument("--threads", type=int, default=3)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    for t in (a.theme if a.theme else sorted(scenes.ELEMENTS)):
        for name, spec in scenes.ELEMENTS[t].items():
            if a.only and name not in a.only:
                continue
            render_element(t, name, spec, a.out, a.threads)


if __name__ == "__main__":
    main()
