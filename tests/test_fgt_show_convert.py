"""tools/fgt/show_convert.py and the showroom turntable set it converts.

Pure host-side tests (no emulator, no Blender).

PATHS ASSUMED (the integrated layout; each falls back to the hand-over folder
art/fgt/_incoming/showroom/ so the module also runs before integration):

    tools/fgt/show_convert.py                      the converter
    art/fgt/cars/showroom/frames/show_car<m>.png   the eight strips
    art/fgt/cars/showroom/show_meta.json           the stated frame / view
    art/fgt/cars/paints.json                       the race set's palettes
    art/fgt/cars/frames/car<m>_t0.png              the race tier-0 strips (control)
    art/fgt/ui/blender/scene_backdrops.py          the room the car stands in
    art/fgt/ui/renders/home_render.png             that room, rendered (3x)
    art/fgt/ui/src/home.png, shop.png              not read (the renders are)

Surface: feature = PNG strip -> SNES 4bpp tile blob + the meta equates, and the
VIEW the strips were rendered from. Output read = the bytes of the written
.bin / .inc files; the pixels of the checked-in strips; the pixels of the
backdrop render. Cycles = encode, --check on fresh / stale / missing output,
every documented refusal driven with a deliberately broken input, and all 64
turntable positions (33 frames + 31 flipped) against the menu's panels.

The view is GROUND-TRUTHED three ways, none through the pipeline's own code:
  * the camera angle is measured from the strips themselves — the two visible
    wheels of a three-quarter frame are a known distance apart in depth, so
    their vertical separation over their horizontal one gives sin(depression)
    — and compared with the stated angle. The same measurement on the race
    tier-0 strips must give the race camera's 31.8 degrees, so the test would
    fail had the showroom set been rendered from the race camera.
  * the stated angle and screen positions are re-derived here from the camera
    line parsed out of scene_backdrops.py, with this module's own projection.
  * that projection is checked against the rendered backdrop: the turntable's
    LED ring, found by colour, lies on the predicted ellipse.
"""
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image


def _repo() -> Path:
    for p in Path(__file__).resolve().parents:
        if (p / "tools" / "fgt" / "geometry.py").is_file():
            return p
    raise RuntimeError("cannot find the repository root (tools/fgt/geometry.py)")


REPO = _repo()
INCOMING = REPO / "art" / "fgt" / "_incoming" / "showroom"
TOOL = REPO / "tools" / "fgt" / "show_convert.py"
if not TOOL.is_file():
    TOOL = INCOMING / "show_convert.py"
ART = REPO / "art" / "fgt" / "cars" / "showroom"
if not (ART / "frames" / "show_car7.png").is_file():
    ART = INCOMING
CARS = REPO / "art" / "fgt" / "cars"
UI = REPO / "art" / "fgt" / "ui"

sys.path.insert(0, str(TOOL.parent))
import show_convert as SV  # noqa: E402

N, BW, BH = SV.N_ANGLES, SV.BOX_W, SV.BOX_H
STEP = 360.0 / 64


def test_the_contract_constants():
    """The numbers the engine's turntable code is built on."""
    assert (N, BW, BH, SV.MARGIN, SV.TILES, SV.FRAME_BYTES) == (33, 64, 48, 2, 48, 1536)
    assert SV.ANGLE_STEP_DEG == STEP == 5.625

have_art = pytest.mark.skipif(not (ART / "frames" / "show_car7.png").is_file()
                              or not (ART / "show_meta.json").is_file()
                              or not (CARS / "paints.json").is_file(),
                              reason="showroom art not present")
have_race = pytest.mark.skipif(not (CARS / "frames" / "car4_t0.png").is_file(),
                               reason="race tier-0 strips not present")
have_scene = pytest.mark.skipif(not (UI / "blender" / "scene_backdrops.py").is_file(),
                                reason="backdrop scene script not present")
have_render = pytest.mark.skipif(not (UI / "renders" / "home_render.png").is_file(),
                                 reason="backdrop render not present")


# ---------------------------------------------------------------------------
# a synthetic, valid source tree
# ---------------------------------------------------------------------------
RAMP = [[8, 16, 24], [41, 49, 57], [82, 90, 99], [123, 132, 140], [165, 173, 181]]
SHARED = {str(i): [i * 8, 255 - i * 8, 40 + i * 4] for i in range(6, 16)}
S_PX, S_DEG, S_AY = 14.1, 9.07, 40
HALF_W, HALF_L = 1.0, 1.8961


def palette():
    return [(255, 0, 255)] + [tuple(c) for c in RAMP] + [tuple(SHARED[str(i)]) for i in range(6, 16)]


def save_p(path, arr, pal):
    im = Image.fromarray(arr.astype(np.uint8), "P")
    im.putpalette([v for c in pal for v in c])
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, transparency=0)


def depth(a):
    th = math.radians(STEP * a)
    return HALF_L * abs(math.cos(th)) + HALF_W * abs(math.sin(th))


def synth_strip():
    """Every frame: a block centred on the seam x = 32 whose lowest row is
    where a car seen from S_DEG at S_PX px/unit puts its footprint."""
    k = S_PX * math.sin(math.radians(S_DEG))
    a = np.zeros((BH, BW * N), np.uint8)
    for f in range(N):
        hw = 10 + f % 5
        bottom = S_AY + round(k * depth(f))
        fr = a[:, f * BW:(f + 1) * BW]
        fr[20:bottom + 1, 32 - hw:32 + hw] = 3
        fr[33, 40] = fr[33, 23] = (f % 15) + 1           # a mirrored pair: frames stay symmetric
    # frame 5, tile (3, 3): row 0 is a pattern worked out by hand in the test
    a[24, 5 * BW + 24:5 * BW + 32] = [1, 2, 4, 8, 15, 3, 5, 10]
    return a


def extents(strip):
    out = []
    for f in range(N):
        ys, xs = np.nonzero(strip[:, f * BW:(f + 1) * BW])
        out.append([int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())])
    return out


def meta_doc(strip):
    return {"models": 8, "angles": N, "box_w": BW, "box_h": BH, "margin": 2,
            "anchor_x": 32, "anchor_y": S_AY, "depression_deg": S_DEG, "px_per_unit": S_PX,
            "car_half_w": HALF_W, "car_half_l": HALF_L,
            "screen": {"home": [70, 143], "shop": [71, 147]},
            "extents": [extents(strip) for _ in range(8)],
            "seat_model": 1, "extents_seat_r": extents(strip)}


def make_src(root: Path, models=(0,)):
    pal = palette()
    root.mkdir(parents=True, exist_ok=True)
    (root / "paints.json").write_text(json.dumps({
        "models": [{"id": i, "ramp": RAMP} for i in range(8)], "shared": SHARED}))
    strip = synth_strip()
    for m in models:
        save_p(root / "frames" / f"show_car{m}.png", strip, pal)
    (root / "show_meta.json").write_text(json.dumps(meta_doc(strip)))
    return pal


def run(src, out, *extra):
    return subprocess.run([sys.executable, str(TOOL), "--src", str(src), "--out", str(out),
                           "--models", "0", *extra], capture_output=True, text=True)


def read_strip(src, m=0):
    return np.asarray(Image.open(src / "frames" / f"show_car{m}.png")).copy()


# ---------------------------------------------------------------------------
# the encoding
# ---------------------------------------------------------------------------
def test_tile_bytes_match_hand_worked_planes(tmp_path):
    """Frame 5, tile row 3, tile column 3 (the 28th tile, row-major), row 0 is
    the pixels 1,2,4,8,15,3,5,10. By hand, bit 7 the left pixel:
      plane 0 (bit 0): 1,0,0,0,1,1,1,0 = $8E    plane 1 (bit 1): 0,1,0,0,1,1,0,1 = $4D
      plane 2 (bit 2): 0,0,1,0,1,0,1,0 = $2A    plane 3 (bit 3): 0,0,0,1,1,0,0,1 = $19
    Rows 1..7 of that tile are all index 3: planes 0 and 1 = $FF, 2 and 3 = $00."""
    make_src(tmp_path / "src")
    r = run(tmp_path / "src", tmp_path / "out")
    assert r.returncode == 0, r.stderr
    blob = (tmp_path / "out" / "fgt_show0.bin").read_bytes()
    assert len(blob) == 33 * 48 * 32 == 50688
    tile = blob[5 * 1536 + 27 * 32:5 * 1536 + 28 * 32]
    assert tile[0:2] == bytes([0x8E, 0x4D])
    assert tile[16:18] == bytes([0x2A, 0x19])
    assert tile[2:16] == bytes([0xFF] * 14) and tile[18:32] == bytes(14)
    # every frame f has index (f % 15) + 1 at pixel (40, 33): tile row 4, column 5
    # (the 38th tile), its row 1, its LEFT pixel = bit 7
    for f in (0, 1, 14, 15, 32):
        t = blob[f * 1536 + 37 * 32:f * 1536 + 38 * 32]
        got = (t[2] >> 7) | (t[3] >> 7) << 1 | (t[18] >> 7) << 2 | (t[19] >> 7) << 3
        assert got == (f % 15) + 1, f


def test_meta_inc_carries_the_frame_and_the_screen_positions(tmp_path):
    make_src(tmp_path / "src")
    assert run(tmp_path / "src", tmp_path / "out").returncode == 0
    inc = (tmp_path / "out" / "fgt_show_meta.inc").read_text(encoding="ascii")
    eq = dict(re.findall(r"^(FGT_SHOW_\w+)\s*=\s*(\d+)\s*$", inc, re.M))
    assert eq == {"FGT_SHOW_MODELS": "8", "FGT_SHOW_ANGLES": "33", "FGT_SHOW_BOX_W": "64",
                  "FGT_SHOW_BOX_H": "48", "FGT_SHOW_ANCHOR_X": "32", "FGT_SHOW_ANCHOR_Y": "40",
                  "FGT_SHOW_TILES": "48", "FGT_SHOW_FRAME_BYTES": "1536", "FGT_SHOW_BYTES": "50688",
                  "FGT_SHOW_SCREEN_X": "70", "FGT_SHOW_SCREEN_Y": "143",
                  "FGT_SHOW_SHOP_SCREEN_X": "71", "FGT_SHOW_SHOP_SCREEN_Y": "147"}


def test_deterministic(tmp_path):
    make_src(tmp_path / "src")
    assert run(tmp_path / "src", tmp_path / "a").returncode == 0
    assert run(tmp_path / "src", tmp_path / "b").returncode == 0
    names = sorted(p.name for p in (tmp_path / "a").iterdir())
    assert names == ["fgt_show0.bin", "fgt_show_meta.inc"]
    for n in names:
        assert (tmp_path / "a" / n).read_bytes() == (tmp_path / "b" / n).read_bytes(), n


def test_check_passes_fresh_and_catches_stale_and_missing(tmp_path):
    make_src(tmp_path / "src")
    out = tmp_path / "out"
    assert run(tmp_path / "src", out).returncode == 0
    assert run(tmp_path / "src", out, "--check").returncode == 0
    p = out / "fgt_show0.bin"
    raw = bytearray(p.read_bytes())
    raw[5] ^= 1
    p.write_bytes(bytes(raw))
    r = run(tmp_path / "src", out, "--check")
    assert r.returncode == 1 and "fgt_show0.bin" in r.stderr and "differs" in r.stderr
    p.unlink()
    r = run(tmp_path / "src", out, "--check")
    assert r.returncode == 1 and "missing" in r.stderr


# ---------------------------------------------------------------------------
# the refusals: each plants one fault in a valid tree
# ---------------------------------------------------------------------------
def break_and_run(tmp_path, breaker):
    src = tmp_path / "src"
    pal = make_src(src)
    breaker(src, pal)
    r = run(src, tmp_path / "out")
    assert not (tmp_path / "out" / "fgt_show0.bin").exists(), "a refused strip was still written"
    return r


def test_valid_tree_is_accepted(tmp_path):
    r = break_and_run_ok(tmp_path)
    assert r.returncode == 0, r.stderr


def break_and_run_ok(tmp_path):
    make_src(tmp_path / "src")
    return run(tmp_path / "src", tmp_path / "out")


def test_refuses_index_outside_the_palette(tmp_path):
    def br(src, pal):
        a = read_strip(src)
        a[30, 7 * BW + 30] = 16
        save_p(src / "frames" / "show_car0.png", a, pal + [(1, 2, 3)])
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "frame 7, pixel (30, 30)" in r.stderr and "index 16" in r.stderr


def test_refuses_a_used_colour_that_is_not_the_models(tmp_path):
    def br(src, pal):
        other = list(pal)
        other[3] = (255, 0, 255)
        save_p(src / "frames" / "show_car0.png", read_strip(src), other)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "palette entry 3" in r.stderr
    assert "frame 0, pixel (22, 20)" in r.stderr          # the first pixel drawn with it


def test_refuses_an_unused_palette_entry_that_is_not_the_models(tmp_path):
    def br(src, pal):
        other = list(pal)
        other[13] = (9, 9, 9)                             # nothing in frames uses 13... but
        a = read_strip(src)
        a[a == 13] = 3                                    # ...make sure of it
        save_p(src / "frames" / "show_car0.png", a, other)
        (src / "show_meta.json").write_text(json.dumps(meta_doc(a)))
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "palette entry 13" in r.stderr and "must match exactly" in r.stderr


def test_refuses_rgb_png_rather_than_matching_colours(tmp_path):
    def br(src, pal):
        Image.open(src / "frames" / "show_car0.png").convert("RGB").save(src / "frames" / "show_car0.png")
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "not an indexed" in r.stderr


def test_refuses_wrong_size(tmp_path):
    def br(src, pal):
        save_p(src / "frames" / "show_car0.png", np.ones((48, 64 * 32), np.uint8), pal)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "expected 2112x48" in r.stderr


def test_refuses_missing_strip(tmp_path):
    def br(src, pal):
        (src / "frames" / "show_car0.png").unlink()
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "show_car0.png" in r.stderr and "missing" in r.stderr


def test_refuses_empty_frame(tmp_path):
    def br(src, pal):
        a = read_strip(src)
        a[:, 9 * BW:10 * BW] = 0
        save_p(src / "frames" / "show_car0.png", a, pal)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "frame 9 touches no pixel" in r.stderr


@pytest.mark.parametrize("x,y", [(1, 30), (62, 30), (30, 1), (30, 46), (0, 0), (63, 47)])
def test_refuses_a_pixel_in_the_margin(tmp_path, x, y):
    def br(src, pal):
        a = read_strip(src)
        a[y, 11 * BW + x] = 15
        save_p(src / "frames" / "show_car0.png", a, pal)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and f"frame 11, pixel ({x}, {y})" in r.stderr and "px margin" in r.stderr


@pytest.mark.parametrize("x,y", [(2, 30), (61, 30), (30, 2)])
def test_the_margin_is_exactly_two_pixels(tmp_path, x, y):
    """A pixel on the first allowed column / row is not a MARGIN fault (it is
    still refused — the frame's extent no longer matches the stated one)."""
    def br(src, pal):
        a = read_strip(src)
        a[y, 11 * BW + x] = 15
        save_p(src / "frames" / "show_car0.png", a, pal)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "px margin" not in r.stderr and "stated extent" in r.stderr


def test_refuses_lopsided_end_on_view(tmp_path):
    def br(src, pal):
        a = read_strip(src)
        a[30, 32 * BW + 25] = 7                           # frame 32, left of the seam only
        save_p(src / "frames" / "show_car0.png", a, pal)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "frame 32, pixel (25, 30)" in r.stderr
    assert "not mirror-symmetric about the anchor seam" in r.stderr


def test_accepts_lopsided_three_quarter_view(tmp_path):
    def br(src, pal):
        a = read_strip(src)
        a[30, 9 * BW + 25] = 7
        save_p(src / "frames" / "show_car0.png", a, pal)
    src = tmp_path / "src"
    pal = make_src(src)
    br(src, pal)
    assert run(src, tmp_path / "out").returncode == 0


@pytest.mark.parametrize("dx,dy", [(1, 0), (-1, 0), (0, 1), (0, -1)])
def test_refuses_a_frame_that_moved_against_its_anchor(tmp_path, dx, dy):
    """One frame nudged by a single pixel, the meta left as it was."""
    def br(src, pal):
        a = read_strip(src)
        f = a[:, 12 * BW:13 * BW].copy()
        a[:, 12 * BW:13 * BW] = np.roll(np.roll(f, dx, axis=1), dy, axis=0)
        save_p(src / "frames" / "show_car0.png", a, pal)
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "frame 12, pixel (" in r.stderr
    assert "moved against its anchor" in r.stderr


@pytest.mark.parametrize("wrong", [36, 38, 42, 44])
def test_refuses_an_anchor_row_the_pixels_do_not_support(tmp_path, wrong):
    """The meta restated with another anchor row, the strip untouched: the
    cars' footprints are no longer where that row says the ground is."""
    def br(src, pal):
        doc = json.loads((src / "show_meta.json").read_text())
        doc["anchor_y"] = wrong
        (src / "show_meta.json").write_text(json.dumps(doc))
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "frame 0, pixel (" in r.stderr
    assert f"stated anchor row {wrong}" in r.stderr and "anchor is not as stated" in r.stderr


def test_refuses_a_set_rendered_from_the_race_camera(tmp_path):
    """Frames whose footprints are 31.8 degrees deep, presented as the 9 degree
    set: the lowest row of the end-on frames is rows too low."""
    def br(src, pal):
        k = S_PX * math.sin(math.radians(31.8))
        a = read_strip(src)
        for f in range(N):
            fr = a[:, f * BW:(f + 1) * BW]
            fr[:] = 0
            fr[8:min(S_AY + round(k * depth(f)), 45) + 1, 20:44] = 3
        save_p(src / "frames" / "show_car0.png", a, pal)
        doc = meta_doc(a)                                 # extents honest, view claimed 9.07
        (src / "show_meta.json").write_text(json.dumps(doc))
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "rendered from another camera" in r.stderr


def test_refuses_a_frame_off_the_anchor_seam(tmp_path):
    """A frame shifted sideways with the meta's extent updated to match: only
    the centring rule can see it."""
    def br(src, pal):
        a = read_strip(src)
        f = a[:, 9 * BW:10 * BW].copy()
        a[:, 9 * BW:10 * BW] = np.roll(f, 3, axis=1)
        save_p(src / "frames" / "show_car0.png", a, pal)
        (src / "show_meta.json").write_text(json.dumps(meta_doc(a)))
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "frame 9, pixel (" in r.stderr
    assert "not on the stated anchor seam" in r.stderr


@pytest.mark.parametrize("key,val", [("box_w", 48), ("box_h", 32), ("angles", 32), ("margin", 0),
                                     ("anchor_x", 30), ("anchor_y", 47), ("anchor_y", 40.5)])
def test_refuses_meta_outside_the_contract(tmp_path, key, val):
    def br(src, pal):
        doc = json.loads((src / "show_meta.json").read_text())
        doc[key] = val
        (src / "show_meta.json").write_text(json.dumps(doc))
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and f"'{key}'" in r.stderr


def test_refuses_missing_meta_and_missing_paints(tmp_path):
    def br(src, pal):
        (src / "show_meta.json").unlink()
    r = break_and_run(tmp_path, br)
    assert r.returncode == 1 and "show_meta.json" in r.stderr and "missing" in r.stderr
    shutil.rmtree(tmp_path / "src")
    make_src(tmp_path / "src")
    (tmp_path / "src" / "paints.json").unlink()
    r = run(tmp_path / "src", tmp_path / "out")
    assert r.returncode == 1 and "paints.json not found" in r.stderr


# ---------------------------------------------------------------------------
# the checked-in art
# ---------------------------------------------------------------------------
def art_meta():
    return json.loads((ART / "show_meta.json").read_text())


# every strip: the eight models, and the SPARRA RS's set R (its driver in the
# car's right seat; show_car1.png has him in its left)
STEMS = [str(m) for m in range(8)] + ["1r"]


def model_of(stem) -> int:
    return int(str(stem)[0])


def art_strip(m):
    return np.asarray(Image.open(ART / "frames" / f"show_car{m}.png"))


def art_extents(mt, stem):
    return mt["extents_seat_r"] if stem == "1r" else mt["extents"][int(stem)]


def convert_art(out):
    return subprocess.run([sys.executable, str(TOOL), "--src", str(ART), "--out", str(out),
                           "--paints", str(CARS / "paints.json")], capture_output=True, text=True)


@have_art
def test_the_art_converts_and_decodes_back(tmp_path):
    """Convert the real strips, then decode each blob with a decoder written
    here (not the tool's) and compare with the PNG pixels."""
    r = convert_art(tmp_path)
    assert r.returncode == 0, r.stderr
    for m in STEMS:
        blob = np.frombuffer((tmp_path / f"fgt_show{m}.bin").read_bytes(), np.uint8)
        assert blob.size == 50688
        tiles = blob.reshape(33, 6, 8, 32)
        lo = tiles[..., :16].reshape(33, 6, 8, 8, 2)
        hi = tiles[..., 16:].reshape(33, 6, 8, 8, 2)
        bits = np.arange(7, -1, -1)
        dec = sum((((pl[..., None] >> bits) & 1).astype(np.uint8) << k)
                  for k, pl in enumerate((lo[..., 0], lo[..., 1], hi[..., 0], hi[..., 1])))
        dec = dec.transpose(0, 1, 3, 2, 4).reshape(33, BH, BW)       # frame, y, x
        want = art_strip(m).reshape(BH, 33, BW).transpose(1, 0, 2)
        assert np.array_equal(dec, want), f"show_car{m}"


@have_art
def test_the_art_converts_the_same_twice(tmp_path):
    assert convert_art(tmp_path / "a").returncode == 0
    assert convert_art(tmp_path / "b").returncode == 0
    names = sorted(p.name for p in (tmp_path / "a").iterdir())
    assert names == sorted([f"fgt_show{m}.bin" for m in STEMS] + ["fgt_show_meta.inc"])
    for n in names:
        assert (tmp_path / "a" / n).read_bytes() == (tmp_path / "b" / n).read_bytes(), n


@have_art
def test_the_art_is_in_each_models_race_palette():
    """Entries 1..15 of every strip are that model's colours in paints.json —
    and, read straight off the race tier-0 strip, the colours the race set is
    drawn in. No index outside 0..15 anywhere."""
    doc = json.loads((CARS / "paints.json").read_text())
    for m in STEMS:
        im = Image.open(ART / "frames" / f"show_car{m}.png")
        assert im.mode == "P" and im.size == (2112, 48)
        raw = im.getpalette()
        got = [tuple(raw[i * 3:i * 3 + 3]) for i in range(16)]
        e = doc["models"][model_of(m)]
        assert "own" not in e, f"model {m}: colours of its own (the seat swap is gone)"
        want = [tuple(c) for c in e["ramp"]] + [tuple(doc["shared"][str(i)]) for i in range(6, 16)]
        assert got[1:] == want, f"show_car{m}"
        assert int(np.asarray(im).max()) <= 15
        race = CARS / "frames" / f"car{m}_t0.png"
        if race.is_file():
            rr = Image.open(race).getpalette()
            assert got[1:] == [tuple(rr[i * 3:i * 3 + 3]) for i in range(1, 16)], f"car{m} vs race strip"


@have_art
def test_the_art_keeps_the_margin_and_the_anchor():
    mt = art_meta()
    assert (mt["anchor_x"], mt["anchor_y"]) == (32, 40)
    assert (mt["box_w"], mt["box_h"], mt["margin"], mt["angles"]) == (64, 48, 2, 33)
    for m in STEMS:
        s = art_strip(m)
        for a in range(33):
            fr = s[:, a * BW:(a + 1) * BW]
            ys, xs = np.nonzero(fr)
            assert xs.min() >= 2 and xs.max() <= 61 and ys.min() >= 2 and ys.max() <= 45, (m, a)
            assert [xs.min(), xs.max(), ys.min(), ys.max()] == art_extents(mt, m)[a], (m, a)
            # the ground point is under the car, not beside or below it
            assert xs.min() < 32 <= xs.max() and ys.min() < 40 < ys.max(), (m, a)
        for a in (0, 32):
            fr = s[:, a * BW:(a + 1) * BW]
            if m == "1":                         # the SPARRA RS: its driver sits in one seat,
                continue                         # set R's end-on view is set L's mirrored
            mir = art_strip("1")[:, a * BW:(a + 1) * BW][:, ::-1] if m == "1r" else fr[:, ::-1]
            assert np.array_equal(fr, mir), (m, a)


@have_art
def test_the_art_is_one_scale_and_follows_the_race_angle_convention():
    """Every car's body is 3.79 units long: broadside (a = 16) all eight must be
    the same length on screen — 2 * half_l * px_per_unit plus the outline, and up
    to three pixels more for the bumpers, exhausts and splitters that overhang
    the body — and within two pixels of one another. And a = 0 is the rear view
    (tail lamps showing, none head-on at a = 32), the nose swinging to the
    viewer's right (at a = 8 the tail lamps are left of the anchor)."""
    mt = art_meta()
    want = 2 * mt["car_half_l"] * mt["px_per_unit"] + 2
    lengths = [mt["extents"][m][16][1] - mt["extents"][m][16][0] + 1 for m in range(8)]
    assert max(lengths) - min(lengths) <= 2, lengths
    for m in range(8):
        assert want - 0.5 <= lengths[m] <= want + 3.0, (m, lengths[m], want)
        s = art_strip(m)
        tail = [(s[:, a * BW:(a + 1) * BW] == 13) for a in range(33)]
        assert tail[0].sum() >= 4 and tail[32].sum() == 0, (m, tail[0].sum(), tail[32].sum())
        xs = np.nonzero(tail[8])[1]
        assert len(xs) and xs.mean() + 0.5 < 32, (m, "tail lamps at a = 8")


# --- ground truth 1: the camera angle, measured from the strips ----------------
THREE_QUARTER = [5, 6, 7, 8, 9, 10, 11, 21, 22, 23, 24, 25, 26, 27]
# models whose four wheels are one size (car_models.py): axle positions in model units
AXLES = {0: (-1.14, 1.16), 2: (-1.16, 1.20), 4: (-1.15, 1.18)}


def wheel_centres(frame):
    """The two visible wheel faces (palette roles 10 and 11, the spoke wedges)
    of a three-quarter frame: centroid of the left cluster, of the right."""
    ys, xs = np.nonzero((frame == 10) | (frame == 11))
    order = np.argsort(xs, kind="stable")
    xs, ys = xs[order], ys[order]
    k = int(np.diff(xs).argmax())
    assert np.diff(xs)[k] >= 4, "the two wheels are not separate clusters"
    return (xs[:k + 1].mean(), ys[:k + 1].mean()), (xs[k + 1:].mean(), ys[k + 1:].mean())


def view_from_wheels(strip):
    """(depression in degrees, px per model unit of wheelbase-direction).
    The near-side wheels are the same size and the same distance out from the
    centre line, so their faces differ only by the wheelbase WB along the car.
    Yawed by t, an orthographic camera at depression d sees them
        dx = s * WB * sin(t) apart across,  dy = s * WB * cos(t) * sin(d) apart down
    so sin(d) = (dy / dx) * tan(t), whatever the scale and the wheelbase; and
    dx / sin(t) = s * WB."""
    num = den = 0.0
    span = []
    for a in THREE_QUARTER:
        (lx, ly), (rx, ry) = wheel_centres(strip[:, a * BW:(a + 1) * BW])
        t = math.radians(STEP * a)
        dx = rx - lx
        dy = (ly - ry) if a < 16 else (ry - ly)           # the nearer wheel is the lower
        c = dx / abs(math.tan(t))
        num += dy * c
        den += c * c
        span.append(dx / math.sin(t))
    return math.degrees(math.asin(num / den)), float(np.mean(span))


@have_art
@pytest.mark.parametrize("m", sorted(AXLES))
def test_view_angle_measured_from_the_wheels_is_the_stated_one(m):
    mt = art_meta()
    deg, span = view_from_wheels(art_strip(m))
    assert abs(deg - mt["depression_deg"]) < 1.0, (m, deg)
    assert abs(deg - 31.8) > 15, "this is the race camera's angle"
    wb = AXLES[m][1] - AXLES[m][0]
    assert abs(span / wb - mt["px_per_unit"]) < 0.4, (m, span / wb)


@have_race
@pytest.mark.parametrize("m", sorted(AXLES))
def test_the_wheel_measurement_reads_the_race_camera_off_the_race_frames(m):
    """The control: the same measurement on the tier-0 race strip gives the
    race camera (31.8 degrees, 15 px/unit). So the measurement can tell the
    two cameras apart, and the test above fails for a set rendered from this one."""
    deg, span = view_from_wheels(np.asarray(Image.open(CARS / "frames" / f"car{m}_t0.png")))
    assert abs(deg - 31.8) < 1.5, (m, deg)
    wb = AXLES[m][1] - AXLES[m][0]
    assert abs(span / wb - 15.0) < 0.4, (m, span / wb)


@have_art
@pytest.mark.parametrize("m,radius,outer", [(0, 0.33, 0.985), (2, 0.35, 0.985), (4, 0.36, 0.975)])
def test_wheel_hubs_sit_where_the_anchor_row_and_the_angle_put_them(m, radius, outer):
    """Broadside (a = 16) the near wheels' hubs are `radius` above the ground
    and `outer` nearer the camera than the ground point, so their faces centre
    on row  anchor + 0.5 - s * (radius * cos d - outer * sin d).  From the race
    camera that would be about six rows lower. Ties the ANCHOR ROW to pixels."""
    mt = art_meta()
    s, d = mt["px_per_unit"], math.radians(mt["depression_deg"])
    fr = art_strip(m)[:, 16 * BW:17 * BW]
    ys = np.nonzero((fr == 10) | (fr == 11))[0]
    got = ys.mean() + 0.5
    want = mt["anchor_y"] + 0.5 - s * (radius * math.cos(d) - outer * math.sin(d))
    assert abs(got - want) < 0.8, (m, got, want)
    d2 = math.radians(31.8)
    assert abs(got - (mt["anchor_y"] + 0.5 - s * (radius * math.cos(d2) - outer * math.sin(d2)))) > 4


# --- ground truth 2: the stated view, re-derived from the backdrop scene --------
def scene_numbers():
    src = (UI / "blender" / "scene_backdrops.py").read_text()
    num = r"(-?\d+(?:\.\d+)?)"
    cams = re.findall(rf"B\.camera\(scene, \({num}, {num}, {num}\), \({num}, {num}, {num}\), "
                      rf"lens={num}, shift_y={num}\)", src)
    assert len(cams) == 2 and cams[0] == cams[1], "home and shop no longer share one camera"
    c = [float(v) for v in cams[0]]
    tx, ty = (float(v) for v in re.search(rf"TX, TY = {num}, {num}", src).groups())
    lx, ly = (float(v) for v in re.search(rf"LX, LY = {num}, {num}", src).groups())
    top = re.search(rf'B\.cyl\("tabletop", \(TX, TY, {num}\), {num}, {num},', src).groups()
    led = re.search(rf'torus\("tableled", \(TX, TY, {num}\), {num}, {num},', src).groups()
    return dict(loc=np.array(c[0:3]), target=np.array(c[3:6]), lens=c[6], shift_y=c[7],
                table=np.array([tx, ty, float(top[0]) + float(top[2]) / 2]), table_r=float(top[1]),
                bay=np.array([lx, ly, 0.0]), led_z=float(led[0]), led_r=float(led[1]))


def project(sc, pts):
    """This module's own pinhole: look-at matrix, 36 mm sensor fitted to the
    picture's width, Blender's shift (in widths; +y moves the scene down)."""
    f = sc["target"] - sc["loc"]
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0.0, 0.0, 1.0])
    r = r / np.linalg.norm(r)
    u = np.cross(r, f)
    v = np.atleast_2d(pts) - sc["loc"]
    focal = sc["lens"] / 36.0 * 256
    z = v @ f
    return np.stack([128 + focal * (v @ r) / z, 112 - focal * (v @ u) / z + sc["shift_y"] * 256], 1)


def local_depression(sc, p, h=1e-4):
    ex, ey = np.array([h, 0, 0]), np.array([0, h, 0])
    dxdX = (project(sc, p + ex) - project(sc, p - ex))[0, 0] / (2 * h)
    dydY = (project(sc, p + ey) - project(sc, p - ey))[0, 1] / (2 * h)
    return math.degrees(math.asin(-dydY / dxdX))


@have_art
@have_scene
def test_the_stated_view_is_the_backdrop_cameras_view_of_the_turntable():
    """The angle the set says it was rendered from is the angle at which the
    backdrop's own camera foreshortens the turntable deck at its centre; the
    screen positions are where that camera puts the turntable centre and the
    lift-bay centre."""
    sc, mt = scene_numbers(), art_meta()
    assert abs(local_depression(sc, sc["table"]) - mt["depression_deg"]) < 0.011
    # the plain line-of-sight angle is within half a degree of it, and nowhere near 31.8
    v = sc["loc"] - sc["table"]
    sight = math.degrees(math.atan2(v[2], math.hypot(v[0], v[1])))
    assert abs(sight - mt["depression_deg"]) < 0.5 and 8 < sight < 10
    for room, p in (("home", sc["table"]), ("shop", sc["bay"])):
        x, y = project(sc, p)[0]
        assert mt["screen"][room] == [math.floor(x + 0.5), math.floor(y)], room
    # the shop floor is seen from within a degree and a half of the same angle
    assert abs(local_depression(sc, sc["bay"]) - mt["depression_deg"]) < 1.5


@have_scene
@have_render
def test_the_projection_agrees_with_the_rendered_backdrop():
    """The turntable's LED ring burns out to blue-white in home_render.png; its
    pixels, found by colour alone, lie on the ellipse project() predicts."""
    sc = scene_numbers()
    im = np.asarray(Image.open(UI / "renders" / "home_render.png").convert("RGB")).astype(np.int32)
    k = im.shape[1] // 256
    assert im.shape[1] == 256 * k and im.shape[0] == 224 * k
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    led = (np.minimum(np.minimum(r, g), b) > 205) & (b > r + 8)
    led[: im.shape[0] // 2] = False                       # the ring light overhead
    ys, xs = np.nonzero(led)
    assert len(ys) > 500, "LED ring not found in the render"
    det = np.stack([(xs + 0.5) / k, (ys + 0.5) / k], 1)
    t = np.linspace(0, 2 * math.pi, 720, endpoint=False)
    ring = np.stack([sc["table"][0] + sc["led_r"] * np.cos(t), sc["table"][1] + sc["led_r"] * np.sin(t),
                     np.full_like(t, sc["led_z"])], 1)
    pred = project(sc, ring)
    dist = np.sqrt(((det[:, None, :] - pred[None, :, :]) ** 2).sum(-1)).min(1)
    assert dist.mean() < 1.0 and dist.max() < 1.5, (dist.mean(), dist.max())
    # and the ring really spans the picture where the maths says its near half does
    assert abs(det[:, 0].max() - pred[:, 0].max()) < 1.5 and abs(det[:, 1].max() - pred[:, 1].max()) < 1.5


# --- the menu frame ----------------------------------------------------------------
PANELS = {"list": (112, 40, 255, 167), "detail": (0, 168, 255, 223), "title": (8, 8, 111, 31)}
FREE = (8, 36, 108, 166)       # game/forge_gt/scenes/menu.asm: what the panels leave


@have_art
@pytest.mark.parametrize("room", ["home", "shop"])
def test_no_turntable_position_enters_a_panel(room):
    """All eight cars, all 64 turntable positions (frame a, or frame 64 - a
    H-flipped about the anchor seam), drawn at the stated ground point: every
    opaque pixel inside the free area with at least 3 px to spare, none in a
    panel rectangle."""
    mt = art_meta()
    gx, gy = mt["screen"][room]
    ax, ay = mt["anchor_x"], mt["anchor_y"]
    for m in STEMS:
        s = art_strip(m)
        for k in range(64):
            fr = s[:, k * BW:(k + 1) * BW] if k < 33 else s[:, (64 - k) * BW:(65 - k) * BW][:, ::-1]
            ys, xs = np.nonzero(fr)
            sx, sy = xs + gx - ax, ys + gy - ay
            assert sx.min() >= FREE[0] + 3 and sx.max() <= FREE[2] - 3, (room, m, k, sx.min(), sx.max())
            assert sy.min() >= FREE[1] + 3 and sy.max() <= FREE[3] - 3, (room, m, k, sy.min(), sy.max())
            for name, (x0, y0, x1, y1) in PANELS.items():
                inside = (sx >= x0) & (sx <= x1) & (sy >= y0) & (sy <= y1)
                assert not inside.any(), (room, m, k, name)
