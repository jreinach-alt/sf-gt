"""SUPERFORGE GT interface art — the converter's contract.

tools/fgt/ui_convert.py is the build-side packer for the title, the menu
backdrops, the font, the panels, the icons and the HUD sprites. These tests
read its OUTPUT bytes (never a proxy):

  * every blob decodes back to its checked-in source, pixel for pixel
    (an independent decode path: the tests carry their own planar decoder);
  * the budgets the art bible sets hold on the real art;
  * the cross-asset palette contract holds (the title's palette-0 colours
    1..3 are the text colours; backdrops leave palettes 0 and 1 to the UI);
  * OBJ sheets address 16x16 / 32x32 sprites the way the SNES does;
  * a broken source is refused with a non-zero exit.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "art" / "fgt" / "ui" / "src"
TOOL = ROOT / "tools" / "fgt" / "ui_convert.py"
SCREENS = {"title": 640, "home": 640, "shop": 640, "event": 640}

pytestmark = pytest.mark.skipif(not (SRC / "font.png").exists(), reason="interface art sources not present")


def run(*args, src=SRC, out=None):
    cmd = [sys.executable, str(TOOL), "--src", str(src)] + list(args)
    if out is not None:
        cmd += ["-o", str(out)]
    return subprocess.run(cmd, capture_output=True, text=True)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("fgt_ui")
    r = run(out=out)
    assert r.returncode == 0, r.stderr
    return out


def planar_decode(data: bytes, bpp: int) -> np.ndarray:
    """an independent SNES planar decoder: (N,8,8) pixel values."""
    size = bpp * 8
    n = len(data) // size
    out = np.zeros((n, 8, 8), dtype=np.uint8)
    for t in range(n):
        for y in range(8):
            for x in range(8):
                v = 0
                for p in range(bpp):
                    byte = data[t * size + (p // 2) * 16 + y * 2 + (p % 2)]
                    v |= ((byte >> (7 - x)) & 1) << p
                out[t, y, x] = v
    return out


def rgb555(words):
    w = np.asarray(words, dtype=np.uint16)
    c = np.stack([w & 31, (w >> 5) & 31, (w >> 10) & 31], axis=-1)
    return ((c << 3) | (c >> 2)).astype(np.uint8)


def source_as_shown(name, screen=False):
    im = Image.open(SRC / name)
    a = np.asarray(im)
    pal = np.array(im.getpalette()[:768] + [0] * 768, dtype=np.int64)[:768].reshape(256, 3)
    v = (pal * 31 + 127) // 255
    rgb = ((v << 3) | (v >> 2)).astype(np.uint8)
    if screen:
        rgb[0:128:16] = rgb[0]
    else:
        rgb[0] = 0
    return a, rgb[a]


def equates(path):
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"^(\w+)\s*=\s*(\d+)", path.read_text(), re.M)}


@pytest.mark.parametrize("name", sorted(SCREENS))
def test_screen_decodes_to_its_source_within_budget(built, name):
    chr_ = (built / f"fgt_ui_{name}_chr.bin").read_bytes()
    mp = np.frombuffer((built / f"fgt_ui_{name}_map.bin").read_bytes(), dtype="<u2")
    pal = np.frombuffer((built / f"fgt_ui_{name}_pal.bin").read_bytes(), dtype="<u2")
    assert mp.size == 32 * 28 and pal.size == 128
    assert len(chr_) % 32 == 0 and 0 < len(chr_) // 32 <= SCREENS[name]
    tiles = planar_decode(chr_, 4)
    assert int((mp & 0x3FF).max()) < len(tiles)
    if name == "title":         # (nt8) its foreground, in front of the evening's sun and moon
        assert (mp & 0x2000).all(), "the title's tiles must have priority"
    else:
        assert not (mp & 0x2000).any(), "priority bit must be clear"
    shown = rgb555(pal)
    out = np.zeros((224, 256, 3), dtype=np.uint8)
    for t, w in enumerate(mp):
        c = tiles[w & 0x3FF]
        if w & 0x4000:
            c = c[:, ::-1]
        if w & 0x8000:
            c = c[::-1, :]
        px = np.where(c == 0, 0, ((w >> 10) & 7) * 16 + c)
        out[(t // 32) * 8:(t // 32) * 8 + 8, (t % 32) * 8:(t % 32) * 8 + 8] = shown[px]
    _, want = source_as_shown(f"{name}.png", screen=True)
    assert np.array_equal(out, want), f"{name}: decoded picture differs from the source"
    # no two CHR tiles are the same picture, flips included
    seen = set()
    for t in tiles:
        keys = {v.tobytes() for v in (t, t[:, ::-1], t[::-1], t[::-1, ::-1])}
        assert not (keys & seen), f"{name}: duplicate tile in CHR"
        seen.add(t.tobytes())


def test_title_palette_zero_carries_the_text_colours(built):
    title = np.frombuffer((built / "fgt_ui_title_pal.bin").read_bytes(), dtype="<u2")
    text = np.frombuffer((built / "fgt_font_pal.bin").read_bytes(), dtype="<u2")
    assert list(title[1:4]) == list(text[1:4])


@pytest.mark.parametrize("name", ["home", "shop", "event"])
def test_backdrops_leave_palettes_0_and_1_to_the_ui(built, name):
    pal = np.frombuffer((built / f"fgt_ui_{name}_pal.bin").read_bytes(), dtype="<u2")
    mp = np.frombuffer((built / f"fgt_ui_{name}_map.bin").read_bytes(), dtype="<u2")
    tiles = planar_decode((built / f"fgt_ui_{name}_chr.bin").read_bytes(), 4)
    text = np.frombuffer((built / "fgt_font_pal.bin").read_bytes(), dtype="<u2")
    panel = np.frombuffer((built / "fgt_ui_panels_pal.bin").read_bytes(), dtype="<u2")
    assert list(pal[1:16]) == list(text[1:16])
    assert list(pal[17:32]) == list(panel[1:16])
    for w in mp:
        if tiles[w & 0x3FF].any():
            assert ((w >> 10) & 7) >= 2, f"{name}: a drawn tile uses a reserved palette"


def test_font_is_96_glyphs_and_decodes_to_source(built):
    data = (built / "fgt_font.bin").read_bytes()
    assert len(data) == 96 * 16
    tiles = planar_decode(data, 2)
    a, _ = source_as_shown("font.png")
    for i in range(96):
        assert np.array_equal(tiles[i], a[(i // 16) * 8:(i // 16) * 8 + 8, (i % 16) * 8:(i % 16) * 8 + 8]), chr(32 + i)
    assert not tiles[0].any(), "space must be the blank tile"
    assert all(tiles[i].any() for i in range(1, 96)), "every other glyph is drawn"


@pytest.mark.parametrize("stem,png,js,prefix", [
    ("fgt_icons", "icons.png", "icons.json", "FGT_ICON_"),
    ("fgt_hud_obj", "hud_obj.png", "hud_obj.json", "FGT_HUD_"),
    ("fgt_digits", "digits.png", "digits.json", "FGT_"),
    ("fgt_fx", "fx.png", "fx.json", "FGT_FX_"),
    ("fgt_splash", "splash.png", "splash.json", "FGT_FX_"),     # (playtest 1) the water splash
])
def test_obj_sheet_sprites_are_addressed_the_snes_way(built, stem, png, js, prefix):
    tiles = planar_decode((built / f"{stem}.bin").read_bytes(), 4)
    eq = equates(built / f"{stem}.inc")
    a, _ = source_as_shown(png)
    meta = json.loads((SRC / js).read_text())["sprites"]
    assert len(tiles) % 16 == 0
    for name, m in meta.items():
        n, w, h = eq[prefix + name], eq[prefix + name + "_W"], eq[prefix + name + "_H"]
        assert (n, w, h) == (m["tile"], m["w"], m["h"])
        art = np.zeros((h, w), dtype=np.uint8)
        for j in range(h // 8):
            for i in range(w // 8):
                assert (n % 16) + i < 16, f"{name} would wrap the 16-tile row"
                art[j * 8:j * 8 + 8, i * 8:i * 8 + 8] = tiles[n + i + 16 * j]
        x0, y0 = (n % 16) * 8, (n // 16) * 8
        assert np.array_equal(art, a[y0:y0 + h, x0:x0 + w]), name
        assert art.any(), f"{name} is empty"


def test_the_splash_is_drawn_in_the_panels_palette(built):
    """(playtest 1) The water splash is OBJ palette 7 in a race, which the
    pause menu fills with the panels' palette (fgt_pause.asm fgpm_arm_far)
    and nothing changes: the sheet must be drawn in exactly that palette, and
    use only its water colours (white, pale blue, the three blues, the dark
    border blue) — the emulator test reads it back from CGRAM."""
    assert Image.open(SRC / "splash.png").getpalette()[:48] == Image.open(SRC / "panels.png").getpalette()[:48]
    a, _ = source_as_shown("splash.png")
    assert set(np.unique(a)) <= {0, 4, 6, 7, 8, 9, 10}, sorted(set(np.unique(a)))


def test_hud_and_digits_share_obj_palette_6_and_panels_have_their_equates(built):
    a, _ = source_as_shown("hud_obj.png")
    assert a.max() <= 15
    im_h = Image.open(SRC / "hud_obj.png").getpalette()[:48]
    im_d = Image.open(SRC / "digits.png").getpalette()[:48]
    im_f = Image.open(SRC / "fx.png").getpalette()[:48]
    assert im_h == im_d == im_f
    eq = equates(built / "fgt_ui_panels.inc")
    tiles = planar_decode((built / "fgt_ui_panels.bin").read_bytes(), 4)
    assert eq["FGT_PANEL_TILES"] == len(tiles)
    assert eq["FGT_PANEL_BLANK"] == 0 and not tiles[0].any()
    for style in ("GLASS", "HEAD"):
        for part in "TL T TR L C R BL B BR".split():
            assert tiles[eq[f"FGT_PANEL_{style}_{part}"]].any()
    for part in ("EE", "FE", "FF", "FG", "GE", "GG", "FL", "LE", "LL"):
        assert tiles[eq[f"FGT_PANEL_STAT_{part}"]].any()


def test_check_mode_and_determinism(built, tmp_path):
    assert run("--check", out=built).returncode == 0
    r = run(out=tmp_path)
    assert r.returncode == 0
    for f in built.iterdir():
        if f.is_file():
            assert (tmp_path / f.name).read_bytes() == f.read_bytes(), f.name
    (tmp_path / "fgt_font.bin").write_bytes(b"\0" * 1536)
    assert run("--check", out=tmp_path).returncode != 0


def test_roundtrip_mode_passes_on_the_real_art(tmp_path):
    r = run("--roundtrip", str(tmp_path / "rt"), out=tmp_path / "out")
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "rt" / "title_roundtrip.png").exists()


def _broken(tmp_path):
    dst = tmp_path / "src"
    shutil.copytree(SRC, dst)
    return dst


def _edit(path, fn):
    im = Image.open(path)
    pal = im.getpalette()
    a = fn(np.array(im))
    out = Image.fromarray(a, "P")
    out.putpalette(pal)
    out.save(path)


def flecks(rgb, mask):
    """pixels in `mask` that are one-pixel horizontal flecks (both horizontal
    neighbours one colour, this pixel another): the ordered dither's mark."""
    c, left, right = rgb[:, 1:-1], rgb[:, :-2], rgb[:, 2:]
    out = np.zeros(mask.shape, dtype=bool)
    out[:, 1:-1] = (left == right).all(2) & (c != left).any(2)
    return out & mask


def test_title_car_nose_is_flat_shaded_for_composite():
    """The title car's nose (the matte compose.py used) in the checked-in
    title picture has no ordered dither — a composite set smears 1-px dither
    and hue-only detail into mush (tools/fgt/ntsc_preview.py) — while the
    dithered picture around it does have flecks (so the measure can see
    dither at all)."""
    sys.path.insert(0, str(ROOT / "art" / "fgt" / "ui"))
    import compose
    nose = compose.nose_mask()
    _, rgb = source_as_shown("title.png", screen=True)
    assert nose.sum() > 2000
    ys, xs = np.nonzero(nose)
    ring = np.zeros_like(nose)
    ring[ys.min():ys.max() + 1, xs.min():xs.max() + 1] = True
    ring &= ~nose
    ring[:100] = False                      # the logo: drawn, not dithered
    inside = flecks(rgb, nose).sum() / nose.sum()
    outside = flecks(rgb, ring).sum() / ring.sum()
    assert inside < 0.03, f"{inside:.1%} of the nose is one-pixel flecks"
    assert outside > 2 * inside, f"flecks: nose {inside:.1%}, around it {outside:.1%}"


def test_quantiser_never_dithers_inside_the_flat_mask():
    """quantize.quantize(flat=mask): a smooth gradient that it dithers
    everywhere else comes out with no one-pixel flecks inside the mask."""
    sys.path.insert(0, str(ROOT / "art" / "fgt" / "ui"))
    import quantize
    x = np.linspace(0.0, 1.0, 256)
    rgb = np.zeros((224, 256, 3), dtype=np.uint8)
    rgb[..., 0] = np.round(40 + 160 * x)[None, :]
    rgb[..., 1] = np.round(20 + 60 * x)[None, :]
    rgb[..., 2] = 60
    flat = np.zeros((224, 256), dtype=bool)
    flat[:112] = True
    idx, pal, _ = quantize.quantize(rgb, range(8), master=12, flat=flat, log=lambda *a: None)
    shown = pal.copy()
    shown[0::16] = pal[0]
    got = shown[idx]
    assert flecks(got, flat).sum() == 0
    assert flecks(got, ~flat).sum() > 100, "the control half was not dithered: the test cannot see dither"


def test_refuses_two_palettes_in_one_tile(tmp_path):
    src = _broken(tmp_path)

    def f(a):
        t = a[104:112, 104:112]
        t[3, 3] = ((((t[0, 0] >> 4) + 1) % 8) << 4) | 5
        t[4, 4] = (t[0, 0] & 0xF0) | 6
        return a
    _edit(src / "title.png", f)
    r = run(src=src, out=tmp_path / "out")
    assert r.returncode != 0 and "one palette per 8x8 tile" in r.stderr


def test_refuses_a_blown_tile_budget(tmp_path):
    src = _broken(tmp_path)
    j = json.loads((src / "screens.json").read_text())
    j["title"]["max_tiles"] = 100
    (src / "screens.json").write_text(json.dumps(j))
    r = run(src=src, out=tmp_path / "out")
    assert r.returncode != 0 and "budget 100" in r.stderr


def test_refuses_a_backdrop_tile_in_a_reserved_palette(tmp_path):
    src = _broken(tmp_path)

    def f(a):
        a[0:8, 0:8] = 16 + 5          # palette 1 belongs to the panels
        return a
    _edit(src / "home.png", f)
    r = run(src=src, out=tmp_path / "out")
    assert r.returncode != 0 and "reserved" in r.stderr


def test_refuses_ink_in_the_space_glyph_and_overlapping_sprites(tmp_path):
    src = _broken(tmp_path)

    def f(a):
        a[2, 2] = 1
        return a
    _edit(src / "font.png", f)
    assert run(src=src, out=tmp_path / "out").returncode != 0
    src2 = _broken(tmp_path / "b")
    txt = (src2 / "icons.json").read_text()
    (src2 / "icons.json").write_text(txt.replace('"tile": 2,', '"tile": 0,', 1))
    r = run(src=src2, out=tmp_path / "out2")
    assert r.returncode != 0 and "overlaps" in r.stderr
