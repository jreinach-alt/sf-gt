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
KINDS = ("chr", "map", "pal", "grad", "math", "backdrop")
MATH_BASE, MATH_BG2 = 0x21, 0x02   # CGADSUB: add, BG1 + backdrop; BG2's enable bit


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
    assert sizes["grad"] == 224 * 3 and sizes["backdrop"] == 2 and sizes["math"] == 224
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
    # (the seam haze) the fog is a FAR-field effect: from line 120 down (130
    # texels and nearer: the braking boards, the rivals one or two lengths
    # ahead) it adds at most 2 units in any channel
    assert grad[120:].max() <= 2, f"the fog reaches the near field: {grad[120].tolist()} on line 120"


@pytest.mark.parametrize("t", THEMES)
def test_decodes_back_to_the_source(converted, t):
    ref = np.asarray(Image.open(SRC / f"sky{t}.png").convert("RGBA")).copy()
    ref[ref[..., 3] == 0] = 0
    got = decode(converted, t)
    diff = (got != ref).any(axis=-1)
    assert not diff.any(), f"{int(diff.sum())} pixels differ, first at {np.argwhere(diff)[0][::-1].tolist()}"


def _lines(converted, t):
    grad = np.frombuffer((converted / f"fgt_sky{t}_grad.bin").read_bytes(), dtype=np.uint8).reshape(224, 3).astype(int)
    math = np.frombuffer((converted / f"fgt_sky{t}_math.bin").read_bytes(), dtype=np.uint8).astype(int)
    spec = json.loads((SRC / f"grad{t}.json").read_text())
    return grad, math, spec, np.array(spec["backdrop"]), np.array(spec["ground"])


def _shown(img, y, add, bd):
    """Line y of the sky band as the PPU shows it where BG2 is in the math:
    each pixel (the backdrop where the panorama is clear) plus the add, 5-bit."""
    px = img[y, :, :3].astype(int) >> 3
    px[img[y, :, 3] == 0] = bd
    return np.minimum(31, px + add)


@pytest.mark.parametrize("t", THEMES)
def test_the_seam_haze_puts_bg2_in_the_math_only_on_the_haze_lines(converted, t):
    """(playtest 1, the seam haze) CGADSUB per line: add, BG1 + backdrop on
    every line — the sky's gradient, the floor's fog, and the clear strip's
    haze — and BG2 as well on one run of lines that ends right over the
    strip: the scenery's feet. Above them the panorama keeps out of the
    math (a silhouette against the glowing sky never takes the sky's add),
    and so it does ON the strip's lines: whatever stands in the strip — a
    grandstand's foot, a hangar, a lantern — keeps its own colours with the
    haze round it, never a light band across it. The scenery's lines are
    opaque; the strip is a clear run down to the seam (a theme may fog no
    scenery at all: its haze starts on the strip)."""
    grad, math, spec, bd, ground = _lines(converted, t)
    assert not (math & 0xC0).any(), "the colour math must be an add, never halved"
    assert ((math & ~MATH_BG2) == MATH_BASE).all(), "every line adds to BG1 and the backdrop"
    img = decode(converted, t)
    clear = img[:, :, 3] == 0
    strip = [y for y in range(H) if clear[y:].any(axis=1).all()]
    assert strip and strip == list(range(strip[0], H)), "the far-ground strip is not a clear run down to the seam"
    ys = strip[0]
    haze = [y for y in range(224) if math[y] & MATH_BG2]
    assert haze == list(range(ys - len(haze), ys)), \
        f"BG2's haze lines {haze} are not one run ending right over the strip (line {ys})"
    assert len(haze) or spec["haze"]["top"] == ys, "no scenery is fogged but the theme does not say so"
    assert not clear[ys - len(haze):ys].any(), "a scenery haze line has a clear pixel"
    assert grad[ys:H].any(axis=1).all(), "a strip line takes no haze"


@pytest.mark.parametrize("t", THEMES)
def test_the_strip_and_the_floor_meet_in_one_haze(converted, t):
    """What a player sees between the scenery and the floor: the clear strip
    shows the backdrop plus each line's add — no three lines in a row one
    colour (the flat band the owner saw), every line within a small step of
    the next, thinning from its brightest at the scenery's foot to the
    floor's seam line as the floor shows it on average (the ground plus the
    line-72 fog add) — the strip's last line and the floor's first meet."""
    grad, math, spec, bd, ground = _lines(converted, t)
    img = decode(converted, t)
    ys = next(y for y in range(H) if (img[y:, :, 3] == 0).any(axis=1).all())
    shown = [tuple(int(v) for v in np.minimum(31, bd + grad[y])) for y in range(ys, H)]
    runs = [shown[k:k + 3] for k in range(len(shown) - 2)]
    assert not any(len(set(r)) == 1 for r in runs), f"three strip lines are one colour: {shown}"
    steps = [max(abs(a - b) for a, b in zip(u, v)) for u, v in zip(shown, shown[1:])]
    assert max(steps, default=0) <= 4, f"the strip changes by {max(steps)} units from one line to the next"
    luma = [2 * r + 5 * g + b for r, g, b in shown]
    # (+2: each channel steps on its own line, so the weighted sum can tick
    # up by a rounding where one channel falls and another rises)
    assert all(b <= a + 2 for a, b in zip(luma, luma[1:])) and luma[-1] < luma[0], \
        f"the strip's haze does not thin toward the floor: {luma}"
    floor = np.minimum(31, ground + grad[G.SEAM])
    seam = max(abs(int(a) - int(b)) for a, b in zip(shown[-1], floor))
    assert seam <= max(steps, default=0) + 1, \
        f"the strip's last line {shown[-1]} and the floor's first {floor.tolist()} are {seam} " \
        f"units apart, more than a step of the strip's own ramp {steps}"
    # and the haze is a haze: brighter than the floor it fades into
    assert luma[0] > 2 * floor[0] + 5 * floor[1] + floor[2], "the strip's haze is no brighter than the floor"


@pytest.mark.parametrize("t", THEMES)
def test_the_scenery_fogs_toward_the_strip(converted, t):
    """On the haze lines above the strip each line, as shown (its pixels plus
    the line's add, clipped), is drawn toward the haze: hardly at all on the
    first haze line, more on every line down, and most of the way on the
    line over the strip — its feet fog, its tops do not; and that line is,
    on average, within a few units of the strip's first line (the scenery
    stands IN the haze, not on top of a stripe)."""
    grad, math, spec, bd, ground = _lines(converted, t)
    img = decode(converted, t)
    haze = [y for y in range(224) if math[y] & MATH_BG2]
    ys = next(y for y in range(H) if (img[y:, :, 3] == 0).any(axis=1).all())
    if not haze:
        # (GRAND CIRCUIT) the theme fogs no scenery: what stands over and in
        # its strip is a solid structure; the haze is the strip's alone
        assert spec["haze"]["top"] == ys
        return
    first = np.minimum(31, bd + grad[ys])
    luma = lambda c: 2 * c[0] + 5 * c[1] + c[2]   # noqa: E731
    target = luma(first)
    moved = []
    for y in range(haze[0], ys):
        raw = luma((img[y, :, :3].astype(int) >> 3).mean(axis=0))
        shown = luma(_shown(img, y, grad[y], bd).mean(axis=0))
        # how far the line is drawn toward the strip's haze, as a fraction of
        # the way (past 1: further still — its light parts clip toward white)
        moved.append((shown - raw) / max(1.0, abs(target - raw)) * (1 if target >= raw else -1))
    assert moved[0] <= 0.2, f"the first haze line is already fogged: {moved[0]:.2f} of the way"
    # (0.15: a line of light pixels clips at white before it has moved as far)
    assert all(b >= a - 0.15 for a, b in zip(moved, moved[1:])), \
        f"the scenery does not fog more line by line toward the strip: {[round(v, 2) for v in moved]}"
    assert moved[-1] >= 0.65, f"the line over the strip is only {moved[-1]:.0%} of the way into the haze"
    above = _shown(img, ys - 1, grad[ys - 1], bd).mean(axis=0)
    assert np.abs(above - first).max() <= 6, \
        f"the line over the strip {above.round(1).tolist()} and the strip {first.tolist()} are a step apart"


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


def _ground_foot(px):
    # the line over the strip painted in the ground colour (the strip starts
    # on line 69 in sky0) ...
    g = np.array(json.loads((SRC / "grad0.json").read_text())["ground"], dtype=np.uint8)
    px[68, :, :3] = (g << 3) | (g >> 2)
    px[68, :, 3] = 255


def _no_haze_colour(spec):
    # ... and a haze that IS the ground, added from the ground: nothing to
    # ramp from the foot to the floor, so the clear strip is one colour
    spec["haze"].update(colour=list(spec["ground"]), base=list(spec["ground"]))
    spec["haze"].pop("white", None)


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
    ("haze over a clear sky", None, lambda s: s["haze"].__setitem__("top", 30), "opaque"),
    ("haze strip a flat band", _ground_foot, _no_haze_colour, "flat band"),
    ("stop range", None, lambda s: s["stops"].__setitem__(0, [0, 40, 0, 0]), "0..31"),
    ("no line 0", None, lambda s: s["stops"].pop(0), "line 0"),
])
def test_violations_are_refused(tmp_path, name, png, js, needle):
    r = _source(tmp_path, png, js)
    assert r.returncode != 0, f"{name}: accepted"
    assert needle in r.stderr, f"{name}: message was {r.stderr!r}"
