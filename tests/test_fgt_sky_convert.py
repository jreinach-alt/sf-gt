"""SUPERFORGE GT sky converter (tools/fgt/sky_convert.py) — art bible section 4.

What is under test, and what each test reads:
  * the SHIPPED sources (art/fgt/sky/sky<t>.png + grad<t>.json) convert inside
    the budget, and the bytes written decode back to the source picture pixel
    for pixel — the decode is an independent 4bpp/tilemap/palette reader in
    this file, not the converter's own;
  * the converter is deterministic (two runs, identical bytes);
  * each format rule and budget is enforced: a source that breaks one is
    refused with a non-zero exit and a message naming the rule.

No emulator: this is a build-time tool test.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "fgt" / "sky_convert.py"
SRC = ROOT / "art" / "fgt" / "sky"
N_THEMES = 11              # circuits: a sky each (tools/fgt/pack.py N_CIRCUITS)
THEMES = [t for t in range(N_THEMES) if (SRC / f"sky{t}.png").exists()]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import geometry as G  # noqa: E402

H = G.SEAM                # the panorama's height: the sky band (camera d: 72)
HAZE_END = int(G.line_of(0.15 * G.FAR_FWD)) + 2   # where the fog has ended
KINDS = ("chr", "map", "pal", "grad", "backdrop")


def run(*args):
    return subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True)


def decode(out: Path, t: int) -> np.ndarray:
    """An independent reader of the five blobs -> H x 512 RGBA (the map's
    rows below the sky band must be the empty tile)."""
    chr_blob = (out / f"fgt_sky{t}_chr.bin").read_bytes()
    words = np.frombuffer((out / f"fgt_sky{t}_map.bin").read_bytes(), dtype="<u2")
    pal = np.frombuffer((out / f"fgt_sky{t}_pal.bin").read_bytes(), dtype="<u2")
    assert len(chr_blob) % 32 == 0 and words.size == 64 * 12 and pal.size == 32
    img = np.zeros((H, 512, 4), dtype=np.uint8)
    assert (words[64 * (H // 8):] == 0x0400).all(), "a map row below the sky band is not empty"
    for cell, w in enumerate(int(v) for v in words[:64 * (H // 8)]):
        ty, tx = divmod(cell, 64)
        tile = chr_blob[(w & 0x3FF) * 32:(w & 0x3FF) * 32 + 32]
        assert len(tile) == 32, f"map cell {cell} names a tile past the CHR"
        for y in range(8):
            for x in range(8):
                bit = 7 - x
                idx = (((tile[2 * y] >> bit) & 1) | (((tile[2 * y + 1] >> bit) & 1) << 1)
                       | (((tile[16 + 2 * y] >> bit) & 1) << 2) | (((tile[17 + 2 * y] >> bit) & 1) << 3))
                if not idx:
                    continue
                c = int(pal[(((w >> 10) & 7) - 1) * 16 + idx])
                rgb = [(c >> s) & 31 for s in (0, 5, 10)]
                px = 7 - x if w & 0x4000 else x
                py = 7 - y if w & 0x8000 else y
                img[ty * 8 + py, tx * 8 + px] = [(v << 3) | (v >> 2) for v in rgb] + [255]
    return img


@pytest.fixture(scope="module")
def converted(tmp_path_factory):
    out = tmp_path_factory.mktemp("sky")
    r = run("--src", SRC, "--out", out)
    assert r.returncode == 0, r.stderr
    return out


def test_sources_present():
    # (new tracks) the six first circuits' skies, RUNWAY 27's (6), and each new
    # circuit's as its art lands (phase 2: 7..10; a circuit without one is
    # built with tools/fgt/placeholder_sky.py)
    assert THEMES[:7] == list(range(7)), f"expected sky themes 0..6 in {SRC}, found {THEMES}"
    # (camera d) the far parallax band is the HUD strip: nothing can be drawn
    # there, so nothing can straddle the parallax seam either
    assert G.SKY_SPLIT == G.HUD_LINES and H == 72


@pytest.mark.parametrize("t", THEMES)
def test_blob_sizes_and_fields(converted, t):
    sizes = {k: (converted / f"fgt_sky{t}_{k}.bin").stat().st_size for k in KINDS}
    assert sizes["map"] == 64 * 12 * 2 and sizes["pal"] == 64
    assert sizes["grad"] == 224 * 3 and sizes["backdrop"] == 2
    assert sizes["chr"] % 32 == 0 and 32 <= sizes["chr"] <= 224 * 32
    chr_blob = (converted / f"fgt_sky{t}_chr.bin").read_bytes()
    assert chr_blob[:32] == bytes(32), "tile 0 must be the empty tile"
    words = np.frombuffer((converted / f"fgt_sky{t}_map.bin").read_bytes(), dtype="<u2")
    assert set(np.unique((words >> 10) & 7)) <= {1, 2}, "palette field must be 1 or 2"
    assert not (words & 0x2000).any(), "priority bit must be 0"
    assert int((words & 0x3FF).max()) < sizes["chr"] // 32
    assert (words[:64 * 3] == 0x0400).all(), "map rows 0..2 (the HUD strip) must be empty"
    pal = np.frombuffer((converted / f"fgt_sky{t}_pal.bin").read_bytes(), dtype="<u2")
    assert pal[0] == 0 and pal[16] == 0 and not (pal & 0x8000).any()
    grad = np.frombuffer((converted / f"fgt_sky{t}_grad.bin").read_bytes(), dtype=np.uint8).reshape(224, 3)
    assert grad.max() <= 31
    assert not grad[HAZE_END:].any(), f"the floor's fog must have faded out by line {HAZE_END}"
    # (camera d) the fog's add rises toward the seam, line by line, and the
    # seam line carries it: the floor's far edge is the hazed one
    floor = grad[G.SEAM:HAZE_END].astype(int).sum(axis=1)
    assert (np.diff(floor) <= 0).all(), "the fog does not thin out with nearness"
    assert floor[0] >= 6, f"the seam line's fog is too faint: {grad[G.SEAM].tolist()}"


@pytest.mark.parametrize("t", THEMES)
def test_decodes_back_to_the_source(converted, t):
    ref = np.asarray(Image.open(SRC / f"sky{t}.png").convert("RGBA")).copy()
    ref[ref[..., 3] == 0] = 0
    got = decode(converted, t)
    diff = (got != ref).any(axis=-1)
    assert not diff.any(), f"{int(diff.sum())} pixels differ, first at {np.argwhere(diff)[0][::-1].tolist()}"


@pytest.mark.parametrize("t", THEMES)
def test_far_ground_matches_the_floor_edge(converted, t):
    """The panorama's last line is the theme's ground colour plus the fog of
    the seam line — what the Mode 7 floor's far edge shows over that ground."""
    spec = json.loads((SRC / f"grad{t}.json").read_text())
    grad = np.frombuffer((converted / f"fgt_sky{t}_grad.bin").read_bytes(), dtype=np.uint8).reshape(224, 3)
    want = [min(31, spec["ground"][i] + int(grad[G.SEAM, i])) for i in range(3)]
    want8 = [(v << 3) | (v >> 2) for v in want]
    row = decode(converted, t)[H - 1]
    assert (row[:, 3] == 255).all(), f"line {H - 1} must be opaque end to end"
    assert (row[:, :3] == want8).all(axis=-1).all(), f"line {H - 1} is not uniformly {want8}"


def test_deterministic_and_check_mode(converted, tmp_path):
    r = run("--src", SRC, "--out", tmp_path)
    assert r.returncode == 0, r.stderr
    for t in THEMES:
        for k in KINDS:
            n = f"fgt_sky{t}_{k}.bin"
            assert (tmp_path / n).read_bytes() == (converted / n).read_bytes(), n
    assert run("--src", SRC, "--out", tmp_path, "--check").returncode == 0
    f = tmp_path / "fgt_sky0_map.bin"
    f.write_bytes(bytes(1) + f.read_bytes()[1:] if f.read_bytes()[0] else b"\x01" + f.read_bytes()[1:])
    r = run("--src", SRC, "--out", tmp_path, "--check", "--themes", 0)
    assert r.returncode != 0 and "stale" in r.stderr


def test_roundtrip_mode(converted, tmp_path):
    r = run("--src", SRC, "--out", converted, "--check", "--roundtrip", tmp_path)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "sky0_roundtrip.png").exists()


# --- violations ----------------------------------------------------------------
def _source(tmp_path, mutate_png=None, mutate_json=None):
    px = np.asarray(Image.open(SRC / "sky0.png").convert("RGBA")).copy()
    spec = json.loads((SRC / "grad0.json").read_text())
    if mutate_png:
        mutate_png(px)
    if mutate_json:
        mutate_json(spec)
    Image.fromarray(px, "RGBA").save(tmp_path / "sky0.png")
    (tmp_path / "grad0.json").write_text(json.dumps(spec))
    return run("--src", tmp_path, "--out", tmp_path / "out", "--themes", 0)


def _noise(px):
    # two legal colours, but every cell a different pattern: 384 unique tiles
    rng = np.random.default_rng(7)
    m = rng.integers(0, 2, (H - 24, 512), dtype=np.uint8)
    px[24:H, :, :3] = np.where(m[..., None] == 1, 255, 0)
    px[24:H, :, 3] = 255


def _many_colours(px):
    for i in range(20):
        c5 = np.array([i, 31 - i, (i * 7) % 32], dtype=np.uint8)
        px[60, i] = [*((c5 << 3) | (c5 >> 2)), 255]


@pytest.mark.parametrize("name, png, js, needle", [
    ("half alpha", lambda px: px.__setitem__((60, 5, 3), 128), None, "alpha must be 0 or 255"),
    ("hud strip", lambda px: px.__setitem__((10, 5), [255, 255, 255, 255]), None, "HUD strip"),
    ("off-grid colour", lambda px: px.__setitem__((60, 5), [250, 3, 77, 255]), None, "5-bit"),
    ("tile budget", _noise, None, "budget"),
    ("colours in a tile", _many_colours, None, "colours"),
    ("haze too long", None, lambda s: (s["fog"].__setitem__("haze", "keep"),
                                       s["stops"].__setitem__(-1, [223, 1, 0, 0])), "haze"),
    ("fog too near", None, lambda s: s["fog"].__setitem__("from", 0.1), "fog"),
    ("stop range", None, lambda s: s["stops"].__setitem__(0, [0, 40, 0, 0]), "0..31"),
    ("no line 0", None, lambda s: s["stops"].pop(0), "line 0"),
])
def test_violations_are_refused(tmp_path, name, png, js, needle):
    r = _source(tmp_path, png, js)
    assert r.returncode != 0, f"{name}: accepted"
    assert needle in r.stderr, f"{name}: message was {r.stderr!r}"
