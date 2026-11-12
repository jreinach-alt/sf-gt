#!/usr/bin/env python3
"""render_tracks.py — SUPERFORGE GT tracks: definitions -> Blender -> renders.

    python art/fgt/tracks/render_tracks.py [track ids...] [--keep-blend]

For each circuit: build the centre line (tools/fgt/trackgeom.py) and the scene
description (scene_themes.py), run Blender headless on blender_build.py to
model and render it top-down at 4096 x 4096, then snap the render to the
scene's materials and write

    art/fgt/tracks/track<t>_top.png        the render, palette-indexed: the
                                           palette index IS the material
    art/fgt/tracks/track<t>_materials.json per index: name, BGR555, surface

These two files are what tools/fgt/tracks_convert.py (the build) consumes;
the build never runs Blender. Needs ~/toolchains/blender/blender (4.2 LTS)
or $BLENDER.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import trackgeom as TG          # noqa: E402
import track_defs               # noqa: E402
import scene_core as SC         # noqa: E402
import scene_themes             # noqa: E402

BLENDER = os.environ.get("BLENDER", str(Path.home() / "toolchains/blender/blender"))
TMP = ROOT / "build" / "fgt_tracks_tmp"


def centre_line(tdef):
    cl = TG.from_def(tdef)
    cl.validate()
    return cl


def render_track(tdef, keep_blend=False):
    t = tdef["id"]
    t0 = time.time()
    cl = centre_line(tdef)
    sc = scene_themes.build_scene(tdef, cl)
    TMP.mkdir(parents=True, exist_ok=True)
    npz = TMP / f"track{t}_scene.npz"
    raw = TMP / f"track{t}_raw.png"
    SC.save_scene(sc, npz)
    cmd = [BLENDER, "-b", "--factory-startup", "-P", str(HERE / "blender_build.py"),
           "--", str(npz), str(raw)]
    if keep_blend:
        cmd.append(str(TMP / f"track{t}.blend"))
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not raw.exists():
        sys.stderr.write(r.stdout[-3000:] + r.stderr[-3000:])
        raise SystemExit(f"track {t}: Blender failed")
    # snap the render to the materials
    rgb = np.asarray(Image.open(raw).convert("RGB")).astype(np.int32)
    cols = np.array(SC.render_colours(sc.mats), dtype=np.int32)
    packed = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    uniq, inv = np.unique(packed, return_inverse=True)
    urgb = np.stack([(uniq >> 16) & 255, (uniq >> 8) & 255, uniq & 255], axis=1)
    d = np.abs(urgb[:, None, :] - cols[None, :, :]).max(axis=2)
    nearest = d.argmin(axis=1)
    worst = int(d.min(axis=1).max())
    if worst > 1:
        bad = urgb[d.min(axis=1) > 1][:5].tolist()
        raise SystemExit(f"track {t}: rendered colours {bad} are not materials "
                         f"(off by {worst}) — the render is not flat")
    idx = nearest[inv].reshape(SC.WORLD, SC.WORLD).astype(np.uint8)
    im = Image.fromarray(idx, "P")
    pal = []
    for _, c, _ in sc.mats:
        pal += [(v << 3) | (v >> 2) for v in c]
    im.putpalette(pal + [0] * (768 - len(pal)))
    out = HERE / f"track{t}_top.png"
    im.save(out, optimize=True)
    used = np.bincount(idx.reshape(-1), minlength=len(sc.mats))
    mats = [{"index": i, "name": n, "rgb555": list(c), "surface": SC.SURFACE_NAMES[s],
             "pixels": int(used[i])} for i, (n, c, s) in enumerate(sc.mats)]
    (HERE / f"track{t}_materials.json").write_text(json.dumps(
        {"track": t, "name": tdef["name"], "materials": mats}, indent=1) + "\n")
    print(f"track {t} {tdef['name']}: {len(sc.batches)} layers, {len(sc.mats)} materials, "
          f"{out.name} {out.stat().st_size / 1e6:.2f} MB, {time.time() - t0:.0f} s")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ids = [int(a) for a in args] or [t["id"] for t in track_defs.TRACKS]
    for tdef in track_defs.TRACKS:
        if tdef["id"] in ids:
            render_track(tdef, keep_blend="--keep-blend" in sys.argv)


if __name__ == "__main__":
    main()
